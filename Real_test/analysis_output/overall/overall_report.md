# Overall analysis - eye-typing experiment

## A. Design and data overview

Conditions (each participant took part in ONE condition = between-subject design):

```
                                      participants  trials  exact_match_pct
method sequence_mode keyboard_layout                                       
covert fixed         normal                      3      45             86.7
       random        normal                      1      15             86.7
overt  fixed         normal                      5      75             66.7
       random        alpha                       1      14             71.4
```

WARNING: random-sequence (SOHAM) and alpha-layout (SSDBB) cells contain ONE participant each, and covert/overt are unbalanced (4 vs 6). Only covert vs overt can be tested formally; fixed vs random and normal vs alpha are descriptive only.

## B. Descriptive statistics

Trial level (all participants):

```
                         n        mean_sd              median_IQR   min     max  skew
metric                                                                               
WPM                    148    1.96 ± 1.15        1.81 [1.09-2.60]  0.04    7.29  1.10
CPM_with_error         148   11.37 ± 6.54      10.82 [6.48-14.99]  0.39   39.07  0.98
CPM_error_free         148   10.37 ± 5.99       9.51 [5.74-13.99]  0.00   28.76  0.67
error_rate             149   6.84 ± 17.54        0.00 [0.00-0.00]  0.00   96.67  3.34
entry_accuracy         149  93.16 ± 17.54  100.00 [100.00-100.00]  3.33  100.00 -3.34
correction_efficiency  110  90.50 ± 19.10   100.00 [90.00-100.00]  0.00  100.00 -2.60
conscientiousness      118  82.82 ± 32.58   100.00 [87.85-100.00]  0.00  100.00 -1.73
TER                    149  29.01 ± 24.32      25.42 [8.00-44.44]  0.00  100.00  0.76
UER                    149   5.90 ± 16.67        0.00 [0.00-0.00]  0.00  100.00  3.94
KSPC                   149    2.52 ± 4.49        1.55 [1.00-2.50]  1.00   52.00  9.34
bs_per_char            149    0.76 ± 2.24        0.27 [0.00-0.75]  0.00   25.50  9.34
iki_median             148    3.55 ± 1.91        3.09 [2.36-4.26]  0.47   17.10  2.77
```

Participant level (mean over trials):

```
                  method sequence_mode keyboard_layout  n_trials   WPM  error_rate  exact_match  correction_efficiency  KSPC
participant_name                                                                                                            
ADI               covert         fixed          normal        15  2.35        1.10        86.67                  88.89  1.54
ANURAG             overt         fixed          normal        15  3.31        7.08        60.00                  78.57  1.24
BASU              covert         fixed          normal        15  2.01        2.28        86.67                  88.32  2.84
BRITTICK           overt         fixed          normal        15  1.96       17.74        53.33                  88.30  2.03
GODU               overt         fixed          normal        15  2.04        5.45        80.00                 100.00  1.42
SAHIL              overt         fixed          normal        15  1.59        7.52        73.33                  90.18  2.40
SAYANTIKA DAS      overt         fixed          normal        15  1.72        4.55        66.67                  88.00  2.46
SOHAM             covert        random          normal        15  1.80        9.04        86.67                  91.49  3.27
SSDBB              overt        random           alpha        14  1.50        7.06        71.43                  97.68  2.27
TUSHI             covert         fixed          normal        15  1.33        6.60        86.67                  91.06  5.71
```

## C. Condition comparisons (participant-level, Mann-Whitney U + bootstrap CI)

Covert (n=4) vs Overt (n=6). With n<=6 per group, p-values have little power; look at effect size (Cliff's delta) and the CI. p_holm = corrected for the 12 metrics tested.

```
                       covert_mean  overt_mean    diff  boot95_low  boot95_high     U      p  cliffs_delta  n_1  n_2  p_holm
metric                                                                                                                      
WPM                          1.873       2.021  -0.148      -0.796        0.395  12.0  1.000         0.000    4    6   1.000
CPM_with_error              10.826      11.692  -0.866      -4.391        2.250  12.0  1.000         0.000    4    6   1.000
CPM_error_free               9.932      10.625  -0.693      -4.363        2.592  11.0  0.914        -0.083    4    6   1.000
error_rate                   4.756       8.232  -3.475      -8.489        0.948   7.0  0.352        -0.417    4    6   1.000
entry_accuracy              95.244      91.768   3.475      -0.906        8.343  17.0  0.352         0.417    4    6   1.000
correction_efficiency       89.938      90.457  -0.519      -6.090        5.457  14.0  0.762         0.167    4    6   1.000
conscientiousness           92.960      74.752  18.208       3.773       33.495  22.0  0.038         0.833    4    6   0.456
TER                         31.246      27.641   3.604     -11.271       17.903  13.0  0.914         0.083    4    6   1.000
UER                          3.413       7.554  -4.141      -9.067        0.572   6.0  0.257        -0.500    4    6   1.000
KSPC                         3.339       1.971   1.369      -0.010        2.985  20.0  0.114         0.667    4    6   1.000
bs_per_char                  1.171       0.481   0.690      -0.018        1.500  20.0  0.114         0.667    4    6   1.000
iki_median                   3.376       3.665  -0.289      -1.452        0.823  10.0  0.762        -0.167    4    6   1.000
```

Means by full condition (descriptive):

```
                       WPM  error_rate  correction_efficiency  KSPC
cond                                                               
covert/fixed/normal   1.90        3.33                  89.38  3.36
covert/random/normal  1.80        9.04                  91.49  3.27
overt/fixed/normal    2.13        8.47                  89.12  1.91
overt/random/alpha    1.50        7.06                  97.68  2.27
```

Words vs sentences by method:

```
                     WPM  error_rate  exact_match
method phrase_type                               
covert sentence     2.20       12.93         0.70
       word         1.71        0.67         0.95
overt  sentence     2.22       19.92         0.21
       word         1.93        2.60         0.90
```

## D. Mixed-effects models (random intercept = participant)

(mixed model skipped: No module named 'statsmodels'; `pip install statsmodels`)

## E. Speed-accuracy trade-off

Trial level  Spearman rho(WPM, error_rate) = 0.18 (p=0.0271, n=148)
Participant level rho = -0.24 (p=0.511, n=10)

## F. Learning / fatigue across trials

Within-participant standardised WPM vs trial number: rho = 0.20, p = 0.0158. NOTE: phrases appear in a fixed order for 'fixed' participants, so trial number is confounded with phrase.

Per-participant rho(trial, WPM):

```
                rho
ADI            0.45
ANURAG         0.22
BASU          -0.15
BRITTICK       0.40
GODU           0.57
SAHIL          0.22
SAYANTIKA DAS  0.05
SOHAM          0.60
SSDBB          0.36
TUSHI         -0.54
```

## G. Stimulus (phrase) effects

Per phrase (sorted by length):

```
                                              len   WPM  sec_per_char  error_rate  exact_match_pct
stimulus                                                                                          
Pain                                            4  1.63          7.38        0.00           100.00
food                                            4  1.83          8.59        0.00           100.00
help                                            4  1.58          7.79        0.00           100.00
sleep                                           5  1.45          8.85        1.67            90.00
Water                                           5  2.03          6.83        0.00           100.00
Doctor                                          6  1.99          7.28        1.67            90.00
family                                          6  1.68          9.17        0.00           100.00
Friends                                         7  2.58          4.57       11.25            70.00
Medicine                                        8  1.81          7.87        1.11            90.00
Uncomfortable                                  13  1.92          7.90        2.59            80.00
I agree with you                               16  2.27          6.78        1.80            70.00
I would like to go home                        23  2.04          7.51       11.67            50.00
the computer is running slowly                 30  2.00         21.09       23.37            40.00
a little encouragement is needed               32  2.29         12.71       27.62            30.00
The quick brown fox jumps over the lazy dog.   44  2.48          6.38       21.30            11.11
```

Time vs phrase length: seconds = 5.0 + 7.07 x chars  (R2 = 0.33)  -> about 7.1 s per character on average.

## H. Error analysis

Residual (uncorrected) errors in final text by type:

```
                  sub  ins  omit  total  method
participant_name                               
ADI                 1    0     1      2  covert
ANURAG             11    8    12     31   overt
BASU                0    1     5      6  covert
BRITTICK           18   32    12     62   overt
GODU                7    0    20     27   overt
SAHIL               0    1    33     34   overt
SAYANTIKA DAS       2    2    17     21   overt
SOHAM              20    7    30     57  covert
SSDBB              13   11     5     29   overt
TUSHI               1    0    29     30  covert
```

Most frequent substitutions (target>typed):

```
     count
S>R      3
O>I      2
 >I      2
E>H      2
E>R      2
O>E      2
D>R      2
E>I      2
E>U      2
N>Q      2
```

Incomplete entries (typed text is a truncated prefix of the stimulus - participant stopped early):

```
                    trials  incomplete_pct  mean_completion
method phrase_type                                         
covert sentence         20            5.00             0.91
       word             40            0.00             1.00
overt  sentence         29           13.79             0.92
       word             60            0.00             0.99
```

5 of 149 trials are truncated prefixes; they explain 53 of 164 omission errors. Per participant:

```
                  incomplete_trials
participant_name                   
ADI                               0
ANURAG                            0
BASU                              0
BRITTICK                          0
GODU                              1
SAHIL                             3
SAYANTIKA DAS                     0
SOHAM                             0
SSDBB                             0
TUSHI                             1
```

Corrections: 949 backspaces removed real errors, 253 removed correct characters, 299 errors remain in final text.

## I. Sensitivity - keystroke log vs final text

Correction metrics split by whether the log replays to the typed response (large gap = logging issue, interpret IF-based metrics with care):

```
                   correction_efficiency  conscientiousness    CER   WPM
stream_consistent                                                       
log != final text                  94.15              87.13  35.12  1.44
log == final text                  88.32              80.52  18.55  2.16
```
