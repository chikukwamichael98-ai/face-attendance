"""Analyze and test Michael's embeddings for face recognition."""

import json
import numpy as np
from typing import Dict, List, Tuple


class MichaelEmbeddingsAnalyzer:
    """Analyzes Michael's embeddings distribution and similarity."""
    
    def __init__(self, embeddings_path: str = 'face-attendance/runs/facenet/embeddings.json'):
        """Load embeddings from JSON."""
        with open(embeddings_path, 'r') as f:
            data = json.load(f)
        
        self.all_embeddings = data['embeddings']
        self.class_to_idx = data['class_to_idx']
        
        # Extract Michael's embeddings
        self.michael_embeddings = [np.array(e['embedding']) for e in self.all_embeddings 
                                   if e['person'] == 'michael']
        self.witness_embeddings = [np.array(e['embedding']) for e in self.all_embeddings 
                                   if e['person'] == 'witness']
        
        # Compute mean embeddings
        self.michael_mean = np.mean(np.stack(self.michael_embeddings), axis=0)
        self.michael_mean = self.michael_mean / np.linalg.norm(self.michael_mean)
        
        self.witness_mean = np.mean(np.stack(self.witness_embeddings), axis=0)
        self.witness_mean = self.witness_mean / np.linalg.norm(self.witness_mean)
    
    def analyze_distribution(self) -> Dict:
        """Analyze Michael's embedding distribution."""
        # Normalize embeddings
        michael_norm = np.array([e / np.linalg.norm(e) for e in self.michael_embeddings])
        
        # Distances from mean
        distances_from_mean = [np.linalg.norm(e - self.michael_mean) for e in michael_norm]
        
        # Pairwise distances (variance)
        pairwise_distances = []
        for i in range(len(michael_norm)):
            for j in range(i + 1, len(michael_norm)):
                dist = np.linalg.norm(michael_norm[i] - michael_norm[j])
                pairwise_distances.append(dist)
        
        return {
            'total_embeddings': len(self.michael_embeddings),
            'embedding_dimension': len(self.michael_embeddings[0]),
            'distance_from_mean': {
                'min': float(np.min(distances_from_mean)),
                'max': float(np.max(distances_from_mean)),
                'mean': float(np.mean(distances_from_mean)),
                'std': float(np.std(distances_from_mean))
            },
            'pairwise_distances': {
                'min': float(np.min(pairwise_distances)),
                'max': float(np.max(pairwise_distances)),
                'mean': float(np.mean(pairwise_distances)),
                'std': float(np.std(pairwise_distances))
            }
        }
    
    def compute_separability(self) -> Dict:
        """Compute separability between Michael and Witness."""
        # Normalize embeddings
        michael_norm = np.array([e / np.linalg.norm(e) for e in self.michael_embeddings])
        witness_norm = np.array([e / np.linalg.norm(e) for e in self.witness_embeddings])
        
        # Distances from Michael mean to Witness embeddings
        michael_to_witness = [np.linalg.norm(self.michael_mean - w) for w in witness_norm]
        
        # Distances from Witness mean to Michael embeddings
        witness_to_michael = [np.linalg.norm(self.witness_mean - m) for m in michael_norm]
        
        return {
            'michael_to_witness_distances': {
                'min': float(np.min(michael_to_witness)),
                'max': float(np.max(michael_to_witness)),
                'mean': float(np.mean(michael_to_witness)),
                'std': float(np.std(michael_to_witness))
            },
            'witness_to_michael_distances': {
                'min': float(np.min(witness_to_michael)),
                'max': float(np.max(witness_to_michael)),
                'mean': float(np.mean(witness_to_michael)),
                'std': float(np.std(witness_to_michael))
            },
            'separability_ratio': float(np.mean(michael_to_witness) / (np.mean([np.linalg.norm(michael_norm[i] - michael_norm[j]) 
                                                                                  for i in range(len(michael_norm))
                                                                                  for j in range(i+1, len(michael_norm))])))
        }
    
    def find_representative_embeddings(self, n: int = 5) -> List[int]:
        """Find the N most representative embeddings for Michael.
        
        Representative = closest to mean embedding.
        """
        michael_norm = np.array([e / np.linalg.norm(e) for e in self.michael_embeddings])
        distances = [np.linalg.norm(e - self.michael_mean) for e in michael_norm]
        
        # Return indices of closest embeddings
        return sorted(range(len(distances)), key=lambda i: distances[i])[:n]
    
    def find_outlier_embeddings(self, n: int = 3) -> List[int]:
        """Find the N most outlier embeddings for Michael."""
        michael_norm = np.array([e / np.linalg.norm(e) for e in self.michael_embeddings])
        distances = [np.linalg.norm(e - self.michael_mean) for e in michael_norm]
        
        # Return indices of farthest embeddings
        return sorted(range(len(distances)), key=lambda i: distances[i], reverse=True)[:n]
    
    def test_recognition_distance(self, query_embedding: np.ndarray, threshold: float = 0.6) -> Tuple[str, float]:
        """Test query embedding against Michael's mean embedding.
        
        Returns:
            (matched_person, distance)
        """
        query_normalized = query_embedding / np.linalg.norm(query_embedding)
        
        # Distance to Michael
        dist_michael = np.linalg.norm(query_normalized - self.michael_mean)
        
        # Distance to Witness
        dist_witness = np.linalg.norm(query_normalized - self.witness_mean)
        
        if dist_michael < dist_witness and dist_michael <= threshold:
            return 'michael', float(dist_michael)
        elif dist_witness <= threshold:
            return 'witness', float(dist_witness)
        else:
            return 'unknown', float(min(dist_michael, dist_witness))
    
    def print_analysis(self):
        """Print detailed analysis."""
        print("\n" + "="*60)
        print("MICHAEL'S EMBEDDINGS ANALYSIS")
        print("="*60)
        
        dist_analysis = self.analyze_distribution()
        print(f"\n📊 Distribution Analysis:")
        print(f"   Total embeddings: {dist_analysis['total_embeddings']}")
        print(f"   Dimension: {dist_analysis['embedding_dimension']}")
        print(f"\n   Distance from mean:")
        for key, val in dist_analysis['distance_from_mean'].items():
            print(f"      {key}: {val:.4f}")
        print(f"\n   Pairwise distances:")
        for key, val in dist_analysis['pairwise_distances'].items():
            print(f"      {key}: {val:.4f}")
        
        sep_analysis = self.compute_separability()
        print(f"\n📏 Separability Analysis:")
        print(f"   Michael-to-Witness distances:")
        for key, val in sep_analysis['michael_to_witness_distances'].items():
            print(f"      {key}: {val:.4f}")
        print(f"   Separability ratio: {sep_analysis['separability_ratio']:.2f}")
        
        print(f"\n⭐ Most representative embeddings (closest to mean):")
        representatives = self.find_representative_embeddings(5)
        for idx, emb_idx in enumerate(representatives, 1):
            michael_norm = np.array([e / np.linalg.norm(e) for e in self.michael_embeddings])
            dist = np.linalg.norm(michael_norm[emb_idx] - self.michael_mean)
            print(f"   {idx}. Embedding #{emb_idx} (distance: {dist:.4f})")
        
        print(f"\n❌ Most outlier embeddings (farthest from mean):")
        outliers = self.find_outlier_embeddings(3)
        for idx, emb_idx in enumerate(outliers, 1):
            michael_norm = np.array([e / np.linalg.norm(e) for e in self.michael_embeddings])
            dist = np.linalg.norm(michael_norm[emb_idx] - self.michael_mean)
            print(f"   {idx}. Embedding #{emb_idx} (distance: {dist:.4f})")
        
        print("\n" + "="*60)


def main():
    """Run analysis."""
    analyzer = MichaelEmbeddingsAnalyzer()
    analyzer.print_analysis()
    
    # Test with a random Michael embedding
    print("\n🧪 Testing with random Michael embedding:")
    test_embedding = analyzer.michael_embeddings[0]
    matched, distance = analyzer.test_recognition_distance(test_embedding, threshold=0.6)
    print(f"   Result: {matched.upper()} (distance: {distance:.4f})")


if __name__ == '__main__':
    main()
