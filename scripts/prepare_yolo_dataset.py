"""Prepare a YOLOv5-style dataset from `dataset/<person>/images` and `dataset/<person>/labels`.

It copies images and labels into `dataset/images/train` and `dataset/images/val` and writes `face-attendance/data.yaml`.

Usage:
  python scripts/prepare_yolo_dataset.py --dataset dataset --out data.yaml --val-split 0.2
"""
import argparse
import os
import shutil
import random


def gather_images(dataset_dir):
    people = [d for d in os.listdir(dataset_dir) if os.path.isdir(os.path.join(dataset_dir, d))]
    items = []  # (person, image_path, label_path)
    for p in people:
        imgs = os.path.join(dataset_dir, p, 'images')
        labels = os.path.join(dataset_dir, p, 'labels')
        if not os.path.isdir(imgs):
            continue
        for fn in os.listdir(imgs):
            if not fn.lower().endswith(('.jpg', '.jpeg', '.png')):
                continue
            img_path = os.path.join(imgs, fn)
            label_path = os.path.join(labels, os.path.splitext(fn)[0] + '.txt')
            items.append((p, img_path, label_path))
    return items


def prepare(dataset_dir, out_yaml, val_split=0.2, seed=42):
    items = gather_images(dataset_dir)
    if len(items) == 0:
        print('No images found under', dataset_dir)
        return
    random.Random(seed).shuffle(items)
    n_val = max(1, int(len(items) * val_split))
    val_items = items[:n_val]
    train_items = items[n_val:]

    base = os.path.join(dataset_dir, 'images')
    train_img_dir = os.path.join(base, 'train')
    val_img_dir = os.path.join(base, 'val')
    train_label_dir = os.path.join(dataset_dir, 'labels', 'train')
    val_label_dir = os.path.join(dataset_dir, 'labels', 'val')

    for d in [train_img_dir, val_img_dir, train_label_dir, val_label_dir]:
        os.makedirs(d, exist_ok=True)

    def copy_items(list_items, img_dest, label_dest):
        for person, img_path, label_path in list_items:
            dst_img = os.path.join(img_dest, f"{person}_{os.path.basename(img_path)}")
            shutil.copyfile(img_path, dst_img)
            if os.path.exists(label_path):
                dst_lbl = os.path.join(label_dest, f"{person}_{os.path.splitext(os.path.basename(label_path))[0]}.txt")
                shutil.copyfile(label_path, dst_lbl)
            else:
                # write default full-frame label class 0
                w, h = 640, 640
                # attempt to use image size if pillow available
                try:
                    from PIL import Image
                    im = Image.open(img_path)
                    w, h = im.size
                except Exception:
                    pass
                # full bbox
                x_c = 0.5; y_c = 0.5; bw = 1.0; bh = 1.0
                with open(os.path.join(label_dest, f"{person}_{os.path.splitext(os.path.basename(img_path))[0]}.txt"), 'w') as f:
                    f.write(f"0 {x_c:.6f} {y_c:.6f} {bw:.6f} {bh:.6f}\n")

    copy_items(train_items, train_img_dir, train_label_dir)
    copy_items(val_items, val_img_dir, val_label_dir)

    # write data.yaml at repo root face-attendance/data.yaml
    names = sorted({p for p,_,_ in items})
    data = {
        'train': os.path.abspath(train_img_dir),
        'val': os.path.abspath(val_img_dir),
        'nc': len(names),
        'names': {i: n for i, n in enumerate(names)}
    }
    import yaml
    with open(out_yaml, 'w') as f:
        yaml.dump(data, f)
    print('Prepared dataset. train=%d val=%d names=%s' % (len(train_items), len(val_items), names))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', default='dataset')
    parser.add_argument('--out', default='data.yaml')
    parser.add_argument('--val-split', type=float, default=0.2)
    args = parser.parse_args()
    prepare(args.dataset, args.out, args.val_split)
