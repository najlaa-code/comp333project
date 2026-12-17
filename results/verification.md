# Verification

- **Time-based cross validation:** 
We evaluated the model using 5 time-based folds, so we could evaluate the model across multiple training and validation periods. This helped us evaluate how the model performed on different time periods.

The resulting Macro-F1 for each fold is as follow:
fold 1 Macro-F1: 0.8329
fold 2 Macro-F1: 0.9129
fold 3 Macro-F1: 0.9080
fold 4 Macro-F1: 0.9315
fold 5 Macro-F1: 0.9710

The mean and standard deviation are:
mean:  0.9112484706850994
std:  0.05031992487136613

Therefore, the average model performance across the 5 folds is 0.91 with a standard deviation of 0.05. We can see over time that the Macro-F1 increased with the later folds as the training dataset got larger. Finally, the standard deviation indicates that the model has only a small variation between folds.

- **Confusion matrix:** 
We made a confusion matrix to evaluate the model's prediction on the test set.

Confusion matrix:
[ 39   8]
[  2 121]

Important metrics:
Accuracy: (TP + TN) / Total = (121 + 39) / 170 = 0.94
Precision: TP / (TP + FP) = 121 / (121 + 8) = 0.94
Recall: TP / (TP + FN) = 121 / (121 + 2) = 0.98

After observing the results, we concluded that the model has high accuracy, precision and recall. Out of the 123 overcrowded cases, it correcly identified 121 of them. However, it also produced 8 false positives (the model wrongly identified 8 not overcrowded cases as overcrowded) in the process. 

Before trusting these metrics, we also verified if the class distibution was fair!

Training distribution: 
                     Count  Percentage
overcrowded_next_08                   
0                      159   28.392857
1                      401   71.607143

Validation distribution: 
                     Count  Percentage
overcrowded_next_08                   
0                       42   24.705882
1                      128   75.294118

Test distribution: 
                     Count  Percentage
overcrowded_next_08                   
0                       47   27.647059
1                      123   72.352941

After calculating the number of cases for each class, we observed that the classes are not perfectly balanced as around 3/4 of cases are overcrowded while 1/4 are not. It is not a major difference in proportion and their proportion is consistent across training, validation and testing, so it is not a major problem.

- **Macro-F1 per hospital:** 
We evaluated the model's Macro-F1 for each hospital to determine how the performance varies across hospitals.

Macro-F1 for each hospital:
   facility_id                                      facility_name  macro-f1  \
8     51235190                                    HÔPITAL DOUGLAS  0.444444   
1     51218097                                  HÔPITAL DE VERDUN  0.473684   
2     51222800                                 CHU SAINTE-JUSTINE  0.473684   
5     51224392                                 HÔPITAL DE LASALLE  0.473684   
7     51228310                                 HÔPITAL DE LACHINE  0.473684   
10    51235919                              HÔPITAL SANTA CABRINI  0.473684   
3     51223279                 L'HÔPITAL DE MONTRÉAL POUR ENFANTS  0.687500   
12    51236313                                 HÔPITAL NOTRE-DAME  0.803922   
14    51248219                        HÔPITAL GÉNÉRAL DE MONTRÉAL  1.000000   
13    51248201                INSTITUT DE CARDIOLOGIE DE MONTRÉAL  1.000000   
11    51236297     CENTRE HOSPITALIER DE L'UNIVERSITÉ DE MONTRÉAL  1.000000   
0     12934659                       HÔPITAL MAISONNEUVE-ROSEMONT  1.000000   
15    51248243                     CENTRE HOSPITALIER DE ST. MARY  1.000000   
6     51228278                       HÔPITAL GÉNÉRAL DU LAKESHORE  1.000000   
4     51223295                             HÔPITAL ROYAL VICTORIA  1.000000   
9     51235307  INSTITUT UNIVERSITAIRE EN SANTÉ MENTALE DE MON...  1.000000   
16    51248250                               HÔPITAL GÉNÉRAL JUIF  1.000000   

number of records  
8                  10  
1                  10  
2                  10  
5                  10  
7                  10  
...
6                  10  
4                  10  
9                  10  
16                 10  

**Correction after the 2-LLM verification review (Claude + Codex, human judgment by Nicole):** the "weak" / "perfect" reading above is misleading. Each hospital has only 10 test nights, so one wrong guess on a hospital's only quiet night drops its Macro-F1 to about 0.47, and every hospital that scored 1.0 had only one kind of night (always or never overcrowded). Counting **mistakes out of 10** instead:

- The model's 10 test mistakes are spread across **8 of 17 hospitals, 1–2 each** (Montréal Children's 2, Douglas 2; Lachine, LaSalle, Verdun, Santa Cabrini, Notre-Dame, Sainte-Justine 1 each).
- Hospitals that were always or never overcrowded were easy to get right (0 mistakes).
- The model does not fail at any particular hospital.

The corrected table (mistakes and overcrowded nights per hospital) is in `notebooks/COMP333_Final_Pipeline.ipynb`, section 4.2b. LLM records: `prompts/verification/`.

- **Leakage checks:** 
We performed multiple checks to ensure that future information was not used to make predictions in our model.

We verified that:
- the input timestamp is before the target timestamp
- the validation dates are after the training dates and that the test dates are after the validation dates
- the weather is from the previous day
- no 08:00 value is used as an input

Therefore, these checks helped to ensure that our model uses only the intended prediction-time features to predict whether the hospital is overcrowded the next day at 08:00am.


