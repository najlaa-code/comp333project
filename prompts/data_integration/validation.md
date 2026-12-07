# Data Integration - Validation 
## 1. Facilities Integration 
### -Hospital ID Matching
### Validation Method:
Compared the data types, unique hospital IDs, and matching records between the Hourly ER and Facilities datasets.
### Validation Result: 
- Both matching keys had the same data type (int64).
- All 120 hospital IDs were successfully matched.
- All 160,292 hourly ER records were preserved.
### Decision:
Retained the existing left join. Claude's additional suggestions, such as validate="m: 1" and indicator=True, were not implemented because the existing checks already confirmed successful matching and record preservation. 
### Measured Effect: 
All 160,292 hourly records were preserved, with a 100% hospital ID matching rate.

### -Redundant Attributes
### Validation Method:
Compared overlapping hospital names, region codes, region names, and slugs after merging.
### Validation Result:
No inconsistencies were identified between the overlapping attributes.
### Decision:
Removed redundant columns after confirming their consistency. Additional suffix customization was unnecessary. 
### Measured Effect: 
Redundant attributes were removed without changing the number of records.

## 2. Cumulative ER Integration 
### -Fiscal Year and Hospital Records
### Validation Method:
Examined the available fiscal years, missing hospital IDs, reporting periods, and duplicate hospital IDs.
### Validation Result:
- Selected the 2026-2027 fiscal year.
- Identified 151 records, including 43 records without hospital IDs.
- Confirmed 108 unique hospital IDs with no duplicate hospital IDs among the valid records.
- The selected records belonged to reporting period 5.
### Decision:
Excluded aggregate records without hospital IDs and retained the selected fiscal year for integration. No additional fiscal year or reporting period filtering was required for the existing integration. 
### Measured Effect: 
43 aggregate records were excluded, leaving 108 unique hospital IDs.

### -Unmatched Hospitals
### Validation Method:
Identified unmatched Montreal hospitals and investigated their presence in the original Cumulative ER dataset across previous fiscal years.
### Validation Result:
- 17 out of 21 Montreal hospitals were successfully matched.
- 22,712 out of 28,056 hourly records were matched (80.95%).
- The four unmatched hospitals appeared in previous fiscal years but were absent from the 2026-2027 records.
### Decision:
Retained all hospitals through a left join and preserved missing cumulative values for subsequent data preparation. Historical records were not substituted automatically because they represent different reporting periods. 
### Measured Effect: 
All 28,056 Montreal hourly records were preserved, with an 80.95% cumulative ER matching rate.

## 3. Weather Integration 
### -Date Standardization
### Validation Method: 
Standardized hourly timestamps and daily weather dates, compared date coverage, and examined matching records after merging.
### Validation Result:
- All 28,056 Montreal hourly records were matched to weather records.
- The weather matching rate was 100%.
- Hourly records from the same date shared the corresponding daily weather information.
- The weather integration did not increase or reduce the number of Montreal hourly records.
### Decision:
Retained the existing date-based left join. Additional time-zone conversion was not implemented because the integration used local timestamps. Time-zone consistency was not independently revalidated. 
### Measured Effect: 
A 100% weather matching rate was achieved without increasing or reducing the number of hourly records.

## 4. Integration Validation 
### -Integrated Dataset Consistency
### Validation Method: 
Examined the final dataset size, geographical scope, hospital count, date range, and duplicate hospital-hour records.
### Validation Result: 
The final integrated dataset contains 28,056 records and 63 columns from 21 Montreal hospitals, covering the period from September 2 to October 28, 2026. No duplicate hospital-hour records were identified, and the weather matching rate was 100%.
### Decision: 
Retained the existing integrated dataset for subsequent data preparation. The completed checks confirmed record preservation, geographical consistency, and the absence of duplicate hospital-hour records. 
### Measured Effect: 
The final dataset contained 28,056 records and 63 columns, with no duplicate hospital-hour records.

### -Potential Data Leakage
### Validation Method:
Reviewed the temporal relationship between hourly ER records, cumulative statistics, daily weather observations, and the prediction target.
### Validation Result:
Potential data leakage risks were identified:
- Complete daily weather observations may contain information unavailable at the prediction time.
- Cumulative statistics may introduce leakage if their publication date is later than the prediction time.
### Decision:
Retained the integrated dataset without modifying the original integration process. Temporal feature availability must be addressed during data preparation and modeling. Only information available at the prediction time should be used as model input. 
### Measured Effect: 
No integration changes were made. The identified risks were deferred to the data preparation stage.

## 5. Validation Summary 
Most recommendations from ChatGPT and Claude were consistent with the existing integration methods and validation results.
Claude provided additional defensive validation techniques, including explicit merge relationship validation, merge indicators, and time-zone checks. These suggestions were reviewed but not implemented or independently tested.
The existing integration process was retained because the completed checks supported successful dataset matching, record preservation, and structural consistency. Temporal data leakage remains a consideration for subsequent pipeline stages.
