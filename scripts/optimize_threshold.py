"""Find optimal recognition threshold based on embedding analysis."""

import json
import numpy as np
from typing import Dict, Tuple, List


class ThresholdOptimizer:
    """Optimize recognition threshold based on embeddings."""
    
    def __init__(self, embeddings_path: str = 'face-attendance/runs/facenet/embeddings.json'):
        """Load embeddings."""
        with open(embeddings_path, 'r') as f:
            data = json.load(f)
        
        self.embeddings = data['embeddings']
        
        # Separate by person
        self.michael = [np.array(e['embedding']) for e in self.embeddings if e['person'] == 'michael']
        self.witness = [np.array(e['embedding']) for e in self.embeddings if e['person'] == 'witness']
        
        # Normalize
        self.michael_norm = np.array([e / np.linalg.norm(e) for e in self.michael])
        self.witness_norm = np.array([e / np.linalg.norm(e) for e in self.witness])
        
        # Compute means
        self.michael_mean = np.mean(self.michael_norm, axis=0)
        self.michael_mean = self.michael_mean / np.linalg.norm(self.michael_mean)
        
        self.witness_mean = np.mean(self.witness_norm, axis=0)
        self.witness_mean = self.witness_mean / np.linalg.norm(self.witness_mean)
    
    def compute_intra_distances(self, person_embeddings: np.ndarray, person_mean: np.ndarray) -> np.ndarray:
        """Compute distances within a person's embeddings."""
        return np.array([np.linalg.norm(e - person_mean) for e in person_embeddings])
    
    def compute_inter_distances(self, person1_embeddings: np.ndarray, person2_mean: np.ndarray) -> np.ndarray:
        """Compute distances between person1's embeddings and person2's mean."""
        return np.array([np.linalg.norm(e - person2_mean) for e in person1_embeddings])
    
    def find_optimal_threshold(self) -> Dict:
        """Find optimal threshold based on ROC-like analysis."""
        michael_intra = self.compute_intra_distances(self.michael_norm, self.michael_mean)
        michael_to_witness = self.compute_inter_distances(self.michael_norm, self.witness_mean)
        witness_intra = self.compute_intra_distances(self.witness_norm, self.witness_mean)
        witness_to_michael = self.compute_inter_distances(self.witness_norm, self.michael_mean)
        
        results = {
            'michael_intra': {
                'distances': michael_intra.tolist(),
                'min': float(np.min(michael_intra)),
                'max': float(np.max(michael_intra)),
                'mean': float(np.mean(michael_intra)),
                'std': float(np.std(michael_intra)),
                '95th_percentile': float(np.percentile(michael_intra, 95))
            },
            'michael_to_witness': {
                'distances': michael_to_witness.tolist(),
                'min': float(np.min(michael_to_witness)),
                'max': float(np.max(michael_to_witness)),
                'mean': float(np.mean(michael_to_witness)),
                'std': float(np.std(michael_to_witness))
            },
            'witness_intra': {
                'distances': witness_intra.tolist(),
                'min': float(np.min(witness_intra)),
                'max': float(np.max(witness_intra)),
                'mean': float(np.mean(witness_intra)),
                'std': float(np.std(witness_intra)),
                '95th_percentile': float(np.percentile(witness_intra, 95))
            },
            'witness_to_michael': {
                'distances': witness_to_michael.tolist(),
                'min': float(np.min(witness_to_michael)),
                'max': float(np.max(witness_to_michael)),
                'mean': float(np.mean(witness_to_michael)),
                'std': float(np.std(witness_to_michael))
            }
        }
        
        # Recommended thresholds
        michael_95 = results['michael_intra']['95th_percentile']
        min_inter = results['michael_to_witness']['min']
        mean_inter = results['michael_to_witness']['mean']
        
        results['recommendations'] = {
            'conservative': float(michael_95),  # Allow 95% of Michael's own embeddings
            'balanced': float((michael_95 + min_inter) / 2),  # Halfway between intra and inter
            'aggressive': float(min_inter * 0.9),  # 90% of smallest inter-person distance
        }
        
        return results
    
    def print_threshold_analysis(self):
        """Print threshold analysis."""
        results = self.find_optimal_threshold()
        
        print("\n" + "="*70)
        print("OPTIMAL THRESHOLD ANALYSIS")
        print("="*70)
        
        print("\n📐 Michael's Embeddings (vs Michael mean):")
        for key, val in results['michael_intra'].items():
            if isinstance(val, list):
                continue
            print(f"   {key}: {val:.4f}")
        
        print("\n📐 Michael vs Witness Mean:")
        for key, val in results['michael_to_witness'].items():
            if isinstance(val, list):
                continue
            print(f"   {key}: {val:.4f}")
        
        print("\n🎯 RECOMMENDED THRESHOLDS:")
        print(f"   Conservative (safer): {results['recommendations']['conservative']:.4f}")
        print(f"     → Accepts ~95% of Michael's embeddings")
        print(f"   ")
        print(f"   Balanced (recommended): {results['recommendations']['balanced']:.4f}")
        print(f"     → Good mix of acceptance and rejection")
        print(f"   ")
        print(f"   Aggressive (stricter): {results['recommendations']['aggressive']:.4f}")
        print(f"     → Highest precision but may miss some Michael faces")
        
        print("\n📊 Witness Embeddings (for comparison):")
        for key, val in results['witness_intra'].items():
            if isinstance(val, list):
                continue
            print(f"   {key}: {val:.4f}")
        
        print(f"\n💡 Separability Gap:")
        intra_gap = results['michael_intra']['mean'] - results['michael_intra']['max']
        inter_gap = results['michael_to_witness']['min'] - results['michael_intra']['max']
        print(f"   Space within Michael: {intra_gap:.4f}")
        print(f"   Space between Michael & Witness: {inter_gap:.4f}")
        print(f"   Ratio: {inter_gap / abs(intra_gap) if intra_gap != 0 else 'inf':.2f}x")
        
        print("\n" + "="*70 + "\n")
        
        return results


def main():
    """Run threshold analysis."""
    optimizer = ThresholdOptimizer()
    optimizer.print_threshold_analysis()


if __name__ == '__main__':
    main()
