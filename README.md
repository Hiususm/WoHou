# WoHou

Includes three main functions.

1) read_and_parse: reads a formatted csv. Conducts some basic checks and prints information to the console. Returns information on the time worked per week, up to now and over the course of the (contract) year. It also prints the total time worked since the start date.

2) export_stats: Exports the desired details to a CSV file.

3) total_hours: Returns the total hours worked from a given date on (optionally up to an end date), in total and per category.

Tested with pandas 2.2 and pandas 3.0.

## Notes

### Adjustments
Note that all parameter definitions are contained in the params file. Adjustments of categories can be made there.

### Holiday Correction
The work time is adjusted for holidays in the following way: 4 weeks of holidays mean that in total there are 48 weeks to work. From these weeks ~10 days are holidays, which land with a probability of 5/7 on a 'good' day. Computed time worked is thus multiplied by the factor: (48-10/49*5)/52. There might be better ways...

The totals from total_hours are not holiday corrected. They are the plain sum of the hours in the csv.

### Contract year and calendar year
The contract year runs from the start date up to the day before its anniversary. The calendar year runs from the start date up to 31 December. The average "per week so far" divides by the weeks elapsed in that period. Once the period is over, it divides by 52 weeks and equals the yearly average.

### Protected Time
The computations exclude the entries in the category 'PR' (Protected Time). This information is excluded in the exported file if the 'exclude' flag is set to true.

### Warnings
read_and_parse will print a warning if you've worked too much already.



```python
import datetime as dt # To set the starting date of the contract
import wohou as wo
```


```python
start = dt.datetime(2023, 9, 1) # Contract started
month = "ALL" # Should one month be computed
which = None # Any special occupation ? e.g. "TA"
import_path = r"Working hours test.csv"
export_path = r"worktime_test.csv"
```


```python
#Prepares the data and prints to console
wh = wo.read_and_parse(import_path, 
                       start = start, 
                       print_info = True, # Print to console ? 
                       calendar = False) # Calendar year or contract year ?
```

    
    - Start of the contract: 2023-09-01 00:00:00
    
    - All averages are corrected for holidays.
    - Average time worked per contract week in the running year is the 
      total worked. I.e., if > 12.6h there is nothing to do anymore
    - Time worked per contract week on average shows the hours worked 
      in the current contract year. I.e., if all stays as is, at the end 
      of the contract year the average time worked for [category] will be equal to this.
    
    Average time worked per contract week in the running year is: 01:03:43 of 12.6h in total.
    Time worked per contract week is on average 01:03:43.
    
    
    Average worked for Teaching Assistance per contract week in the running contract year is: 00:26:49 of <5h in total.
    Time worked per contract week for Teaching Assistance is on average 00:26:49.
    
    
    Average worked for Admin (Proctoring etc.) per contract week in the running contract year is: 00:14:20 of <4.6h in total.
    Time worked per contract week for Admin (Proctoring etc.) is on average 00:14:20.
    
    
    Average worked for Research Assistance per contract week in the running contract year is: 00:02:37 of <4.6h in total.
    Time worked per contract week for Research Assistance is on average 00:02:37.
    
    
    Average worked for Thesis Supervision per contract week in the running contract year is: 00:19:56 of <3h in total.
    Time worked per contract week for Thesis Supervision is on average 00:19:56.
    
    
    Average Protected Time used per contract week in the running contract year is: 00:19:56 of >12.6h in total.
    Protected Time used per contract week is on average 00:19:56.
    
    
    Total time worked from 2023-09-01 on (without Protected Time): 49.90h (49:54)
      Teaching Assistance: 21.00h (21:00)
      Admin (Proctoring etc.): 11.23h (11:14)
      Research Assistance: 2.05h (02:03)
      Thesis Supervision: 15.62h (15:37)
      Protected Time (not in the total): 15.62h (15:37)
    


```python
#Total hours from a given date on ('until' is optional, both days are included)
hours = wo.total_hours(wh, since = "2023-10-01", until = "2023-12-31")
hours["Total"], hours["TA"]
```

    Total time worked from 2023-10-01 to 2023-12-31 (without Protected Time): 22.98h (22:59)
      Teaching Assistance: 16.62h (16:37)
      Admin (Proctoring etc.): 6.37h (06:22)
      Research Assistance: 0.00h (00:00)
      Thesis Supervision: 0.00h (00:00)
      Protected Time (not in the total): 0.00h (00:00)
    

    (22.983333333333334, 16.616666666666667)


```python
#Exports
wo.export_stats(wh = wh,
                path = export_path,
                which = which,
                month = month,
                start = start,
                exclude = False)
```
