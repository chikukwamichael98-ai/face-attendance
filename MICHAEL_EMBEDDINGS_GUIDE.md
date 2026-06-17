"""Quick Start Guide for Face Recognition with Michael's Embeddings

This guide shows how to use the embeddings for real-time face recognition.
"""

# ============================================================================
# QUICK START GUIDE
# ============================================================================

# 1. ANALYZE MICHAEL'S EMBEDDINGS
# ============================================================================
# 
# Run this to understand Michael's embedding profile:
# 
#   python face-attendance/scripts/analyze_michael_embeddings.py
#
# Output shows:
#   - 56 embeddings for Michael
#   - 512-dimensional vectors  
#   - Distribution statistics
#   - Separability from witness
#   - Representative and outlier embeddings


# 2. FIND OPTIMAL THRESHOLD
# ============================================================================
#
# Run this to find the best recognition threshold:
#
#   python face-attendance/scripts/optimize_threshold.py
#
# Output recommends three thresholds:
#   - Conservative (1.2377): Accepts ~95% of Michael's embeddings
#   - Balanced (1.3282): Recommended for most use cases
#   - Aggressive (1.2769): Highest precision, may miss some faces


# 3. RUN LIVE RECOGNITION - MICHAEL FOCUS
# ============================================================================
#
# Real-time face recognition optimized for Michael:
#
#   python face-attendance/scripts/michael_recognition.py --threshold 1.33
#
# Features:
#   - Press 'q' to quit
#   - Press 'c' to capture frames
#   - Press 't' to adjust threshold in real-time
#   - Logs attendance to MongoDB
#   - Shows recognition distance for each face


# 4. USE THE RECOGNITION MODULE IN YOUR CODE
# ============================================================================
#
# from utils.face_recognition import FaceRecognizer, AttendanceLogger
#
# # Initialize recognizer
# recognizer = FaceRecognizer(threshold=1.33)
# logger = AttendanceLogger()
#
# # Process a face image (160x160 BGR)
# person, distance, embedding = recognizer.recognize_face(face_image)
#
# if person == 'michael':
#     logged, status = logger.log_attendance('michael', distance)
#     print(f"Michael {status}")


# 5. ANALYZE SPECIFIC EMBEDDINGS
# ============================================================================
#
# from scripts.analyze_michael_embeddings import MichaelEmbeddingsAnalyzer
#
# analyzer = MichaelEmbeddingsAnalyzer()
#
# # Get embedding statistics
# stats = analyzer.analyze_distribution()
# print(f"Std Dev: {stats['distance_from_mean']['std']}")
#
# # Find representative embeddings
# reps = analyzer.find_representative_embeddings(n=5)
# print(f"5 most representative: {reps}")
#
# # Test recognition on a query embedding
# matched, distance = analyzer.test_recognition_distance(query_emb)


# ============================================================================
# KEY METRICS FOR MICHAEL'S EMBEDDINGS
# ============================================================================
#
# Distribution Quality:
#   - Mean distance from center: 0.9794
#   - Std deviation: 0.1589 (good consistency)
#   - Range: 0.7332 - 1.3628
#
# Recognition Performance:
#   - Min distance to Witness: 1.4188
#   - Max distance within Michael: 1.3628
#   - Separation margin: 0.056 (tight but adequate)
#
# Recommended Settings:
#   - Threshold: 1.33 (balanced approach)
#   - Skip frames: 3 (detect every 3 frames)
#   - Confidence threshold: > 0.9
#   - Throttle: 30 seconds between logs


# ============================================================================
# EMBEDDING STATISTICS
# ============================================================================
#
# Total Embeddings: 87
#   - Michael: 56
#   - Witness: 31
#
# Embedding Dimension: 512
#
# Quality Indicators:
#   - Michael 95th percentile: 1.2377 (consistency)
#   - Separability ratio: 1.47x (clear separation from witness)


# ============================================================================
# TROUBLESHOOTING
# ============================================================================
#
# If recognition isn't working well:
#
# 1. Threshold too strict?
#    → Run optimize_threshold.py to find better value
#    → Try threshold 1.33 (balanced recommendation)
#
# 2. Too many false positives?
#    → Increase threshold (e.g., 1.35)
#    → Check outlier embeddings: analyze_michael_embeddings.py
#
# 3. Missing detections?
#    → Lower threshold (e.g., 1.25)
#    → Check representative embeddings
#    → Ensure good lighting conditions
#
# 4. MongoDB not updating?
#    → Run: python face-attendance/scripts/check_employees_db.py
#    → Verify MongoDB connection
#    → Check attendance collection


# ============================================================================
# FILES CREATED FOR MICHAEL EMBEDDINGS
# ============================================================================
#
# utils/face_recognition.py
#   - EmbeddingStore: Manages embeddings
#   - FaceRecognizer: Complete recognition pipeline
#   - AttendanceLogger: MongoDB logging
#
# scripts/analyze_michael_embeddings.py
#   - Distribution analysis
#   - Separability computation
#   - Representative/outlier embeddings
#   - Recognition testing
#
# scripts/optimize_threshold.py
#   - Threshold optimization
#   - ROC-like analysis
#   - Recommendation engine
#
# scripts/michael_recognition.py
#   - Real-time Michael-focused recognition
#   - Interactive threshold adjustment
#   - Frame capture functionality
#   - Live session statistics


# ============================================================================
# NEXT STEPS
# ============================================================================
#
# 1. Test threshold analysis:
#    python face-attendance/scripts/optimize_threshold.py
#
# 2. Test Michael recognition in real-time:
#    python face-attendance/scripts/michael_recognition.py
#
# 3. Integrate into your application:
#    from utils.face_recognition import FaceRecognizer
#
# 4. Monitor performance and adjust threshold if needed
#
# 5. Check MongoDB for logged attendance:
#    db.attendance.find({'person': 'michael'})
