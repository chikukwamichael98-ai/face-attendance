"""Generate embeddings for images in the dataset directory and store them in MongoDB.

Usage:
python scripts/auto_embedding.py --dataset dataset --mongo-uri mongodb://localhost:27017 --mongo-db face_attendance
"""
import argparse
import os
from facenet_pytorch import MTCNN, InceptionResnetV1
from PIL import Image
import numpy as np
from pymongo import MongoClient


def process_dataset(dataset_dir, mongo_uri, mongo_db):
    mtcnn = MTCNN(image_size=160, margin=0)
    resnet = InceptionResnetV1(pretrained='vggface2').eval()
    client = MongoClient(mongo_uri)
    db = client[mongo_db]
    col = db['employees']

    for person in os.listdir(dataset_dir):
        person_dir = os.path.join(dataset_dir, person)
        if not os.path.isdir(person_dir):
            continue
        imgs_dir = os.path.join(person_dir, 'images')
        if not os.path.isdir(imgs_dir):
            continue
        embeddings = []
        for fn in os.listdir(imgs_dir):
            p = os.path.join(imgs_dir, fn)
            try:
                img = Image.open(p).convert('RGB')
            except Exception:
                continue
            face = mtcnn(img)
            if face is None:
                continue
            with __import__('torch').no_grad():
                emb = resnet(face.unsqueeze(0)).cpu().numpy().reshape(-1)
            embeddings.append(emb)
        if len(embeddings) == 0:
            print(f'No embeddings for {person}')
            continue
        mean_emb = np.mean(np.stack(embeddings), axis=0).astype(float).tolist()
        col.update_one({'_id': person}, {'$set': {'name': person, 'embedding': mean_emb}}, upsert=True)
        print(f'Indexed {person} -> {len(embeddings)} images')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--dataset', required=True)
    parser.add_argument('--mongo-uri', default=os.environ.get('MONGO_URI', 'mongodb://localhost:27017'))
    parser.add_argument('--mongo-db', default=os.environ.get('MONGO_DB', 'face_attendance'))
    args = parser.parse_args()
    process_dataset(args.dataset, args.mongo_uri, args.mongo_db)
