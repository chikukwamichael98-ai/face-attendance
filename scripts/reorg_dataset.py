"""Reorganize dataset folders into YOLOv5 expected layout.

For each person folder under `dataset/NAME`, this script ensures:
  dataset/NAME/images/  <- image files
  dataset/NAME/labels/  <- label files (may be empty)

If images are nested in a same-named subfolder (e.g. dataset/michael/michael/*.jpg)
they are moved into dataset/michael/images/.
"""
import os
import shutil


def ensure_layout(dataset_root):
    for name in os.listdir(dataset_root):
        person_dir = os.path.join(dataset_root, name)
        if not os.path.isdir(person_dir):
            continue
        imgs_dir = os.path.join(person_dir, 'images')
        lbls_dir = os.path.join(person_dir, 'labels')
        os.makedirs(imgs_dir, exist_ok=True)
        os.makedirs(lbls_dir, exist_ok=True)

        # if there's a nested folder with images (common case), move them
        nested = os.path.join(person_dir, name)
        if os.path.isdir(nested):
            for fn in os.listdir(nested):
                src = os.path.join(nested, fn)
                if os.path.isfile(src) and fn.lower().endswith(('.jpg', '.jpeg', '.png')):
                    dst = os.path.join(imgs_dir, fn)
                    if not os.path.exists(dst):
                        shutil.move(src, dst)
            # remove nested dir if empty
            try:
                os.rmdir(nested)
            except Exception:
                pass

        # also move any loose images directly under person_dir into images/
        for fn in os.listdir(person_dir):
            src = os.path.join(person_dir, fn)
            if os.path.isfile(src) and fn.lower().endswith(('.jpg', '.jpeg', '.png')):
                dst = os.path.join(imgs_dir, fn)
                if not os.path.exists(dst):
                    shutil.move(src, dst)

    print('Reorganization complete for', dataset_root)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', default='face-attendance/dataset')
    args = parser.parse_args()
    ensure_layout(args.dataset)
