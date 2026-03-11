"""Check embeddings distribution in embeddings.json"""
import json

with open('face-attendance/runs/facenet/embeddings.json', 'r') as f:
    data = json.load(f)

embeddings = data['embeddings']
michael_count = sum(1 for e in embeddings if e['person'] == 'michael')
witness_count = sum(1 for e in embeddings if e['person'] == 'witness')

print(f'Class mapping: {data["class_to_idx"]}')
print(f'\nTotal embeddings: {len(embeddings)}')
print(f'Michael: {michael_count}')
print(f'Witness: {witness_count}')

print(f'\nFirst 10 persons:')
for i, e in enumerate(embeddings[:10]):
    print(f'  {i+1}. {e["person"]} (label: {e["label"]})')

print(f'\nLast 10 persons:')
for i, e in enumerate(embeddings[-10:], start=len(embeddings)-9):
    print(f'  {i}. {e["person"]} (label: {e["label"]})')

# Check label distribution
label_counts = {}
for e in embeddings:
    label = e['label']
    label_counts[label] = label_counts.get(label, 0) + 1

print(f'\nLabel distribution:')
for label, count in sorted(label_counts.items()):
    person_name = [k for k, v in data['class_to_idx'].items() if v == label][0]
    print(f'  Label {label} ({person_name}): {count} embeddings')
