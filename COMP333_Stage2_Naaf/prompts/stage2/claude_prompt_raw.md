I'm working on a data science project predicting whether Montréal emergency rooms will exceed 100% stretcher occupancy at 8 AM the next day, using information available by 11 PM.

Our dataset has 28,056 records from 21 facilities, with 5,383 missing occupancy values. We retain genuine occupancy readings above 100%, exclude missing target labels, and use chronological training and test splits.

Recommend approaches for missing-value handling, outlier detection, feature transformation and preventing data leakage. Explain what you would validate before accepting each recommendation.
