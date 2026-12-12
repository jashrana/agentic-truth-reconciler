# Gold data review

Drafted by Claude from FinanceBench evidence (ADR 0006); not yet human-reviewed.
The ledger is synthetic. Rows marked (extra) are unused distractors.

**50 cases, 48 pass the checks, 2 fail.**

- financebench_id_04980: self-check: computed 4.6250, answer $4.60
- financebench_id_05718: self-check: computed 0.3890, answer $0.40

## financebench_id_02608 · BESTBUY_2017_10K

In agreement with the information outlined in the income statement, what is the FY2015 - FY2017 3 year average net profit margin (as a %) for Best Buy? Answer in units of percents and round to one decimal place.

- Answer `2.8%`, computed `2.8141` PERCENT: pass
- Formula: `(net_income_FY2015/revenue_FY2015 + net_income_FY2016/revenue_FY2016 + net_income_FY2017/revenue_FY2017)/3*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| net_income_FY2017 | Net earnings attributable to Best Buy Co., Inc. shareholders | 1228 | USD_MILLIONS | 55 |
| net_income_FY2016 | Net earnings attributable to Best Buy Co., Inc. shareholders | 897 | USD_MILLIONS | 55 |
| net_income_FY2015 | Net earnings attributable to Best Buy Co., Inc. shareholders | 1233 | USD_MILLIONS | 55 |
| revenue_FY2017 | Revenue | 39403 | USD_MILLIONS | 55 |
| revenue_FY2016 | Revenue | 39528 | USD_MILLIONS | 55 |
| revenue_FY2015 | Revenue | 40339 | USD_MILLIONS | 55 |
| (extra) | Operating income | 1854 | USD_MILLIONS | 55 |
| (extra) | Gross profit | 9440 | USD_MILLIONS | 55 |
| (extra) | Net earnings from continuing operations | 1207 | USD_MILLIONS | 55 |

## financebench_id_02981 · CORNING_2021_10K

Taking into account the information outlined in the income statement, what is the FY2019 - FY2021 3 year average unadjusted operating income % margin for Corning? Answer in units of percents and round to one decimal place.

- Answer `10.3%`, computed `10.2849` PERCENT: pass
- Formula: `(operating_income_FY2019/revenue_FY2019 + operating_income_FY2020/revenue_FY2020 + operating_income_FY2021/revenue_FY2021)/3*100`
- Split: dirty (revenue_FY2020: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| operating_income_FY2021 | Operating income | 2112 | USD_MILLIONS | 64 |
| operating_income_FY2020 | Operating income | 509 | USD_MILLIONS | 64 |
| operating_income_FY2019 | Operating income | 1306 | USD_MILLIONS | 64 |
| revenue_FY2021 | Net sales | 14082 | USD_MILLIONS | 64 |
| revenue_FY2020 | Net sales | 11303 | USD_MILLIONS | 64 |
| revenue_FY2019 | Net sales | 11503 | USD_MILLIONS | 64 |
| (extra) | Gross margin | 5063 | USD_MILLIONS | 64 |
| (extra) | Cost of sales | 9019 | USD_MILLIONS | 64 |
| (extra) | Income before income taxes | 2397 | USD_MILLIONS | 64 |

## financebench_id_02987 · ACTIVISIONBLIZZARD_2019_10K

What is the FY2019 fixed asset turnover ratio for Activision Blizzard? Fixed asset turnover ratio is defined as: FY2019 revenue / (average PP&E between FY2018 and FY2019). Round your answer to two decimal places. Base your judgments on the information provided primarily in the statement of income and the statement of financial position.

- Answer `24.26`, computed `24.2579` RATIO: pass
- Formula: `revenue_FY2019/((net_ppe_FY2018 + net_ppe_FY2019)/2)`
- Split: dirty (net_ppe_FY2019: SOURCE_CONFLICT, ledger now {'value': '262', 'unit': 'USD_MILLIONS', 'label': 'Property and equipment, net', 'fiscal_period': 'FY2019'})

| key | label | value | unit | page |
|---|---|---|---|---|
| net_ppe_FY2019 | Property and equipment, net | 253 | USD_MILLIONS | 68 |
| net_ppe_FY2018 | Property and equipment, net | 282 | USD_MILLIONS | 68 |
| (extra) | Total assets | 19845 | USD_MILLIONS | 68 |
| (extra) | Total current assets | 7292 | USD_MILLIONS | 68 |
| revenue_FY2019 | Total net revenues | 6489 | USD_MILLIONS | 69 |
| (extra) | Product sales | 1975 | USD_MILLIONS | 69 |

## financebench_id_03029 · 3M_2018_10K

What is the FY2018 capital expenditure amount (in USD millions) for 3M? Give a response to the question by relying on the details shown in the cash flow statement.

- Answer `$1577.00`, computed `1577.0000` USD_MILLIONS: pass
- Formula: `capex_FY2018`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| capex_FY2018 | Purchases of property, plant and equipment (PP&E) | -1577 | USD_MILLIONS | 59 |
| (extra) | Depreciation and amortization | 1488 | USD_MILLIONS | 59 |
| (extra) | Net cash provided by (used in) operating activities | 6439 | USD_MILLIONS | 59 |
| (extra) | Proceeds from sale of PP&E and other assets | 262 | USD_MILLIONS | 59 |

## financebench_id_03031 · LOCKHEEDMARTIN_2021_10K

What is Lockheed Martin's FY2021 net working capital? Define net working capital as total current assets less total current liabilities. Answer in USD millions. Respond to the question by assuming the perspective of an investment analyst who can only use the details shown within the balance sheet.

- Answer `$5818.00`, computed `5818.0000` USD_MILLIONS: pass
- Formula: `total_current_assets_FY2021 - total_current_liabilities_FY2021`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| total_current_assets_FY2021 | Total current assets | 19815 | USD_MILLIONS | 67 |
| total_current_liabilities_FY2021 | Total current liabilities | 13997 | USD_MILLIONS | 67 |
| (extra) | Total assets | 50873 | USD_MILLIONS | 67 |
| (extra) | Inventories | 2981 | USD_MILLIONS | 67 |

## financebench_id_03069 · AMD_2015_10K

Answer the following question as if you are an equity research analyst and have lost internet connection so you do not have access to financial metric providers. According to the details clearly outlined within the P&L statement and the statement of cash flows, what is the FY2015 depreciation and amortization (D&A from cash flow statement) % margin for AMD?

- Answer `4.2%`, computed `4.1844` PERCENT: pass
- Formula: `depreciation_amortization_FY2015/revenue_FY2015*100`
- Split: dirty (depreciation_amortization_FY2015: SOURCE_CONFLICT, ledger now {'value': '176', 'unit': 'USD_MILLIONS', 'label': 'Depreciation and amortization', 'fiscal_period': 'FY2015'})

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2015 | Net revenue | 3991 | USD_MILLIONS | 55 |
| (extra) | Gross margin | 1080 | USD_MILLIONS | 55 |
| depreciation_amortization_FY2015 | Depreciation and amortization | 167 | USD_MILLIONS | 59 |
| (extra) | Stock-based compensation expense | 63 | USD_MILLIONS | 59 |

## financebench_id_03282 · NETFLIX_2017_10K

What is Netflix's year end FY2017 total current liabilities (in USD millions)? Base your judgments on the information provided primarily in the balance sheet.

- Answer `$5466.00`, computed `5466.3120` USD_MILLIONS: pass
- Formula: `total_current_liabilities_FY2017`
- Split: dirty (total_current_liabilities_FY2017: SCHEMA_DRIFT, ledger now {'value': '5466312', 'unit': 'USD_THOUSANDS', 'label': 'Current liabilities subtotal', 'fiscal_period': 'FY2017'})

| key | label | value | unit | page |
|---|---|---|---|---|
| total_current_liabilities_FY2017 | Total current liabilities | 5466312 | USD_THOUSANDS | 44 |
| (extra) | Total current assets | 7669974 | USD_THOUSANDS | 44 |
| (extra) | Total liabilities | 15430786 | USD_THOUSANDS | 44 |
| (extra) | Accounts payable | 359555 | USD_THOUSANDS | 44 |

## financebench_id_03471 · GENERALMILLS_2020_10K

By drawing conclusions from the information stated only in the statement of financial position, what is General Mills's FY2020 working capital ratio? Define working capital ratio as total current assets divided by total current liabilities. Round your answer to two decimal places.

- Answer `0.68`, computed `0.6836` RATIO: pass
- Formula: `total_current_assets_FY2020/total_current_liabilities_FY2020`
- Split: dirty (total_current_assets_FY2020: SCHEMA_DRIFT, ledger now {'value': '5121.3', 'unit': 'USD_MILLIONS', 'label': 'Current assets subtotal', 'fiscal_period': 'FY2020'})

| key | label | value | unit | page |
|---|---|---|---|---|
| total_current_assets_FY2020 | Total current assets | 5121.3 | USD_MILLIONS | 49 |
| total_current_liabilities_FY2020 | Total current liabilities | 7491.5 | USD_MILLIONS | 49 |
| (extra) | Total assets | 30806.7 | USD_MILLIONS | 49 |
| (extra) | Inventories | 1426.3 | USD_MILLIONS | 49 |

## financebench_id_03473 · COCACOLA_2017_10K

What is the FY2017 return on assets (ROA) for Coca Cola? ROA is defined as: FY2017 net income / (average total assets between FY2016 and FY2017). Round your answer to two decimal places. Give a response to the question by relying on the details shown in the balance sheet and the P&L statement.

- Answer `0.01`, computed `0.0142` RATIO: pass
- Formula: `net_income_FY2017/((total_assets_FY2016 + total_assets_FY2017)/2)`
- Split: dirty (total_assets_FY2017: SOURCE_CONFLICT, ledger now {'value': '82561', 'unit': 'USD_MILLIONS', 'label': 'Total assets', 'fiscal_period': 'FY2017'})

| key | label | value | unit | page |
|---|---|---|---|---|
| net_income_FY2017 | Net income attributable to shareowners of The Coca-Cola Company | 1248 | USD_MILLIONS | 73 |
| (extra) | Consolidated net income | 1283 | USD_MILLIONS | 73 |
| total_assets_FY2017 | Total assets | 87896 | USD_MILLIONS | 75 |
| total_assets_FY2016 | Total assets | 87270 | USD_MILLIONS | 75 |
| (extra) | Total current assets | 36545 | USD_MILLIONS | 75 |

## financebench_id_03531 · NIKE_2019_10K

According to the details clearly outlined within the balance sheet, how much total current assets did Nike have at the end of FY2019? Answer in USD millions.

- Answer `$16525.00`, computed `16525.0000` USD_MILLIONS: pass
- Formula: `total_current_assets_FY2019`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| total_current_assets_FY2019 | Total current assets | 16525 | USD_MILLIONS | 53 |
| (extra) | Total assets | 23717 | USD_MILLIONS | 53 |
| (extra) | Inventories | 5622 | USD_MILLIONS | 53 |

## financebench_id_03620 · PEPSICO_2022_10K

What is the FY2022 unadjusted EBITDA less capex for PepsiCo? Define unadjusted EBITDA as unadjusted operating income + depreciation and amortization [from cash flow statement]. Answer in USD millions. Respond to the question by assuming the perspective of an investment analyst who can only use the details shown within the statement of cash flows and the income statement.

- Answer `$9068.00`, computed `9068.0000` USD_MILLIONS: pass
- Formula: `operating_income_FY2022 + depreciation_amortization_FY2022 - capex_FY2022`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| operating_income_FY2022 | Operating Profit | 11512 | USD_MILLIONS | 61 |
| (extra) | Net Revenue | 86392 | USD_MILLIONS | 61 |
| depreciation_amortization_FY2022 | Depreciation and amortization | 2763 | USD_MILLIONS | 63 |
| capex_FY2022 | Capital spending | -5207 | USD_MILLIONS | 63 |
| (extra) | Net Cash Provided by Operating Activities | 10811 | USD_MILLIONS | 63 |

## financebench_id_03718 · LOCKHEEDMARTIN_2022_10K

What is Lockheed Martin's 2 year total revenue CAGR from FY2020 to FY2022 (in units of percents and round to one decimal place)? Provide a response to the question by primarily using the statement of income.

- Answer `0.4%`, computed `0.4470` PERCENT: pass
- Formula: `((revenue_FY2022/revenue_FY2020)**0.5 - 1)*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2022 | Total net sales | 65984 | USD_MILLIONS | 62 |
| revenue_FY2020 | Total net sales | 65398 | USD_MILLIONS | 62 |
| (extra) | Operating profit | 8348 | USD_MILLIONS | 62 |
| (extra) | Gross profit | 8287 | USD_MILLIONS | 62 |

## financebench_id_03838 · BLOCK_2020_10K

What is the FY2019 - FY2020 total revenue growth rate for Block (formerly known as Square)? Answer in units of percents and round to one decimal place. Approach the question asked by assuming the standpoint of an investment banking analyst who only has access to the statement of income.

- Answer `101.5%`, computed `101.4974` PERCENT: pass
- Formula: `(revenue_FY2020 - revenue_FY2019)/revenue_FY2019*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2020 | Total net revenue | 9497578 | USD_THOUSANDS | 85 |
| revenue_FY2019 | Total net revenue | 4713500 | USD_THOUSANDS | 85 |
| (extra) | Gross profit | 2733409 | USD_THOUSANDS | 85 |
| (extra) | Bitcoin revenue | 4571543 | USD_THOUSANDS | 85 |

## financebench_id_03849 · MGMRESORTS_2020_10K

What is the FY2018 - FY2020 3 year average of capex as a % of revenue for MGM Resorts? Answer in units of percents and round to one decimal place. Please utilize information provided primarily within the statement of cash flows and the statement of income.

- Answer `7.9%`, computed `7.8701` PERCENT: pass
- Formula: `(capex_FY2018/revenue_FY2018 + capex_FY2019/revenue_FY2019 + capex_FY2020/revenue_FY2020)/3*100`
- Split: dirty (revenue_FY2020: SOURCE_CONFLICT, ledger now {'value': '5385600', 'unit': 'USD_THOUSANDS', 'label': 'Revenues', 'fiscal_period': 'FY2020'})

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2020 | Revenues | 5162082 | USD_THOUSANDS | 64 |
| revenue_FY2019 | Revenues | 12899672 | USD_THOUSANDS | 64 |
| revenue_FY2018 | Revenues | 11763096 | USD_THOUSANDS | 64 |
| (extra) | Casino | 2871720 | USD_THOUSANDS | 64 |
| (extra) | Operating income (loss) | -642434 | USD_THOUSANDS | 64 |
| capex_FY2020 | Capital expenditures, net of construction payable | -270579 | USD_THOUSANDS | 66 |
| capex_FY2019 | Capital expenditures, net of construction payable | -739006 | USD_THOUSANDS | 66 |
| capex_FY2018 | Capital expenditures, net of construction payable | -1486843 | USD_THOUSANDS | 66 |
| (extra) | Depreciation and amortization | 1210556 | USD_THOUSANDS | 66 |

## financebench_id_03856 · ADOBE_2017_10K

What is the FY2017 operating cash flow ratio for Adobe? Operating cash flow ratio is defined as: cash from operations / total current liabilities. Round your answer to two decimal places. Please utilize information provided primarily within the balance sheet and the cash flow statement.

- Answer `0.83`, computed `0.8258` RATIO: pass
- Formula: `cash_from_operations_FY2017/total_current_liabilities_FY2017`
- Split: dirty (cash_from_operations_FY2017: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| total_current_liabilities_FY2017 | Total current liabilities | 3527457 | USD_THOUSANDS | 56 |
| (extra) | Total current assets | 7247813 | USD_THOUSANDS | 56 |
| cash_from_operations_FY2017 | Net cash provided by operating activities | 2912853 | USD_THOUSANDS | 60 |
| (extra) | Net income | 1693954 | USD_THOUSANDS | 60 |

## financebench_id_03882 · AMCOR_2020_10K

What is Amcor's year end FY2020 net AR (in USD millions)? Address the question by adopting the perspective of a financial analyst who can only use the details shown within the balance sheet.

- Answer `$1616.00`, computed `1615.9000` USD_MILLIONS: pass
- Formula: `accounts_receivable_FY2020`
- Split: dirty (accounts_receivable_FY2020: SCHEMA_DRIFT, ledger now {'value': '1615.9', 'unit': 'USD_THOUSANDS', 'label': 'Trade receivables, net', 'fiscal_period': 'FY2020'})

| key | label | value | unit | page |
|---|---|---|---|---|
| accounts_receivable_FY2020 | Trade receivables, net | 1615.9 | USD_MILLIONS | 49 |
| (extra) | Inventories, net | 1831.9 | USD_MILLIONS | 49 |
| (extra) | Trade payables | 2170.8 | USD_MILLIONS | 49 |
| (extra) | Total current assets | 4534.7 | USD_MILLIONS | 49 |

## financebench_id_04080 · NIKE_2021_10K

When primarily referencing the income statement and the statement of financial position, what is the FY2021 inventory turnover ratio for Nike? Inventory turnover ratio is defined as: (FY2021 COGS) / (average inventory between FY2020 and FY2021). Round your answer to two decimal places.

- Answer `3.46`, computed `3.4563` RATIO: pass
- Formula: `cogs_FY2021/((inventory_FY2020 + inventory_FY2021)/2)`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2021 | Cost of sales | 24576 | USD_MILLIONS | 58 |
| (extra) | Revenues | 44538 | USD_MILLIONS | 58 |
| inventory_FY2021 | Inventories | 6854 | USD_MILLIONS | 60 |
| inventory_FY2020 | Inventories | 7367 | USD_MILLIONS | 60 |
| (extra) | Accounts receivable, net | 4463 | USD_MILLIONS | 60 |

## financebench_id_04103 · GENERALMILLS_2019_10K

What is the FY2019 cash conversion cycle (CCC) for General Mills? CCC is defined as: DIO + DSO - DPO. DIO is defined as: 365 * (average inventory between FY2018 and FY2019) / (FY2019 COGS). DSO is defined as: 365 * (average accounts receivable between FY2018 and FY2019) / (FY2019 Revenue). DPO is defined as: 365 * (average accounts payable between FY2018 and FY2019) / (FY2019 COGS + change in inventory between FY2018 and FY2019). Round your answer to two decimal places. Address the question by using the line items and information shown within the income statement and the balance sheet.

- Answer `-3.7`, computed `-3.7006` RATIO: pass
- Formula: `365*((inventory_FY2018 + inventory_FY2019)/2)/cogs_FY2019 + 365*((accounts_receivable_FY2018 + accounts_receivable_FY2019)/2)/revenue_FY2019 - 365*((accounts_payable_FY2018 + accounts_payable_FY2019)/2)/(cogs_FY2019 + (inventory_FY2019 - inventory_FY2018))`
- Split: dirty (inventory_FY2018: SOURCE_CONFLICT, ledger now {'value': '1734.3', 'unit': 'USD_MILLIONS', 'label': 'Inventories', 'fiscal_period': 'FY2018'})

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2019 | Net sales | 16865.2 | USD_MILLIONS | 52 |
| cogs_FY2019 | Cost of sales | 11108.4 | USD_MILLIONS | 52 |
| (extra) | Operating profit | 2515.9 | USD_MILLIONS | 52 |
| inventory_FY2019 | Inventories | 1559.3 | USD_MILLIONS | 54 |
| inventory_FY2018 | Inventories | 1642.2 | USD_MILLIONS | 54 |
| accounts_receivable_FY2019 | Receivables | 1679.7 | USD_MILLIONS | 54 |
| accounts_receivable_FY2018 | Receivables | 1684.2 | USD_MILLIONS | 54 |
| accounts_payable_FY2019 | Accounts payable | 2854.1 | USD_MILLIONS | 54 |
| accounts_payable_FY2018 | Accounts payable | 2746.2 | USD_MILLIONS | 54 |
| (extra) | Total current assets | 4186.5 | USD_MILLIONS | 54 |

## financebench_id_04171 · MGMRESORTS_2018_10K

Basing your judgments off of the balance sheet, what is the year end FY2018 amount of accounts payable for MGM Resorts? Answer in USD millions.

- Answer `$303.00`, computed `302.5780` USD_MILLIONS: pass
- Formula: `accounts_payable_FY2018`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| accounts_payable_FY2018 | Accounts payable | 302578 | USD_THOUSANDS | 56 |
| (extra) | Construction payable | 311793 | USD_THOUSANDS | 56 |
| (extra) | Total current liabilities | 2948882 | USD_THOUSANDS | 56 |
| (extra) | Accounts receivable, net | 657206 | USD_THOUSANDS | 56 |

## financebench_id_04209 · COSTCO_2021_10K

Using only the information within the balance sheet, how much total assets did Costco have at the end of FY2021? Answer in USD millions.

- Answer `$59268.00`, computed `59268.0000` USD_MILLIONS: pass
- Formula: `total_assets_FY2021`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| total_assets_FY2021 | Total assets | 59268 | USD_MILLIONS | 37 |
| (extra) | Total current assets | 29505 | USD_MILLIONS | 37 |
| (extra) | Total liabilities | 41190 | USD_MILLIONS | 37 |

## financebench_id_04254 · AMERICANWATERWORKS_2021_10K

Basing your judgments off of the cash flow statement and the income statement, what is American Water Works's FY2021 unadjusted operating income + depreciation and amortization from the cash flow statement (unadjusted EBITDA) in USD millions?

- Answer `$1832.00`, computed `1832.0000` USD_MILLIONS: pass
- Formula: `operating_income_FY2021 + depreciation_amortization_FY2021`
- Split: dirty (operating_income_FY2021: SCHEMA_DRIFT, ledger now {'value': '1196', 'unit': 'USD_MILLIONS', 'label': 'Income from operations', 'fiscal_period': 'FY2021'})

| key | label | value | unit | page |
|---|---|---|---|---|
| operating_income_FY2021 | Operating income | 1196 | USD_MILLIONS | 85 |
| (extra) | Operating revenues | 3930 | USD_MILLIONS | 85 |
| depreciation_amortization_FY2021 | Depreciation and amortization | 636 | USD_MILLIONS | 87 |
| (extra) | Net cash provided by operating activities | 1441 | USD_MILLIONS | 87 |

## financebench_id_04302 · NIKE_2018_10K

We need to calculate a reasonable approximation (or exact number if possible) of a financial metric. Basing your judgment by information plainly provided in the statement of income, what is Nike's three year average of cost of goods sold as a % of revenue from FY2016 to FY2018? Answer in units of percents and round to one decimal place.

- Answer `55.1%`, computed `55.1146` PERCENT: pass
- Formula: `(cogs_FY2016/revenue_FY2016 + cogs_FY2017/revenue_FY2017 + cogs_FY2018/revenue_FY2018)/3*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2018 | Cost of sales | 20441 | USD_MILLIONS | 45 |
| cogs_FY2017 | Cost of sales | 19038 | USD_MILLIONS | 45 |
| cogs_FY2016 | Cost of sales | 17405 | USD_MILLIONS | 45 |
| revenue_FY2018 | Revenues | 36397 | USD_MILLIONS | 45 |
| revenue_FY2017 | Revenues | 34350 | USD_MILLIONS | 45 |
| revenue_FY2016 | Revenues | 32376 | USD_MILLIONS | 45 |
| (extra) | Gross profit | 15956 | USD_MILLIONS | 45 |
| (extra) | Demand creation expense | 3577 | USD_MILLIONS | 45 |

## financebench_id_04412 · LOCKHEEDMARTIN_2020_10K

We need to calculate a reasonable approximation (or exact number if possible) of a financial metric. Basing your judgment by information plainly provided in the balance sheet and the P&L statement, what is Lockheed Martin's FY2020 asset turnover ratio? Asset turnover ratio is defined as: FY2020 revenue / (average total assets between FY2019 and FY2020). Round your answer to two decimal places.

- Answer `1.33`, computed `1.3314` RATIO: pass
- Formula: `revenue_FY2020/((total_assets_FY2019 + total_assets_FY2020)/2)`
- Split: dirty (revenue_FY2020: SOURCE_CONFLICT, ledger now {'value': '62789', 'unit': 'USD_MILLIONS', 'label': 'Total net sales', 'fiscal_period': 'FY2020'})

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2020 | Total net sales | 65398 | USD_MILLIONS | 66 |
| (extra) | Operating profit | 8644 | USD_MILLIONS | 66 |
| total_assets_FY2020 | Total assets | 50710 | USD_MILLIONS | 68 |
| total_assets_FY2019 | Total assets | 47528 | USD_MILLIONS | 68 |
| (extra) | Total current assets | 19378 | USD_MILLIONS | 68 |

## financebench_id_04417 · BESTBUY_2019_10K

What is the year end FY2019 total amount of inventories for Best Buy? Answer in USD millions. Base your judgments on the information provided primarily in the balance sheet.

- Answer `$5409.00`, computed `5409.0000` USD_MILLIONS: pass
- Formula: `inventory_FY2019`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| inventory_FY2019 | Merchandise inventories | 5409 | USD_MILLIONS | 51 |
| (extra) | Total current assets | 8870 | USD_MILLIONS | 51 |
| (extra) | Total assets | 12901 | USD_MILLIONS | 51 |
| (extra) | Receivables, net | 1015 | USD_MILLIONS | 51 |

## financebench_id_04458 · NETFLIX_2015_10K

We want to calculate a financial metric. Please help us compute it by basing your answers off of the statement of income and the statement of cash flows. Here's the question: what is the FY2015 unadjusted EBITDA % margin for Netflix? Calculate unadjusted EBITDA using unadjusted operating income and D&A (from cash flow statement).

- Answer `5.4%`, computed `5.4297` PERCENT: pass
- Formula: `(operating_income_FY2015 + depreciation_amortization_FY2015)/revenue_FY2015*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2015 | Revenues | 6779511 | USD_THOUSANDS | 39 |
| operating_income_FY2015 | Operating income | 305826 | USD_THOUSANDS | 39 |
| (extra) | Net income | 122641 | USD_THOUSANDS | 39 |
| depreciation_amortization_FY2015 | Depreciation and amortization of property, equipment and intangibles | 62283 | USD_THOUSANDS | 41 |
| (extra) | Amortization of streaming content assets | 3405382 | USD_THOUSANDS | 41 |

## financebench_id_04481 · PEPSICO_2022_10K

What is the FY2022 unadjusted EBITDA % margin for PepsiCo? Calculate unadjusted EBITDA using unadjusted operating income and D&A (from cash flow statement). Give a response to the question by relying on the details shown in the statement of cash flows and the P&L statement.

- Answer `16.5%`, computed `16.5235` PERCENT: pass
- Formula: `(operating_income_FY2022 + depreciation_amortization_FY2022)/revenue_FY2022*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2022 | Net Revenue | 86392 | USD_MILLIONS | 61 |
| operating_income_FY2022 | Operating Profit | 11512 | USD_MILLIONS | 61 |
| (extra) | Gross profit | 45816 | USD_MILLIONS | 61 |
| depreciation_amortization_FY2022 | Depreciation and amortization | 2763 | USD_MILLIONS | 63 |
| (extra) | Operating lease right-of-use asset amortization | 517 | USD_MILLIONS | 63 |

## financebench_id_04660 · BLOCK_2016_10K

Considering the data in the balance sheet, what is Block's (formerly known as Square) FY2016 working capital ratio? Define working capital ratio as total current assets divided by total current liabilities. Round your answer to two decimal places.

- Answer `1.73`, computed `1.7342` RATIO: pass
- Formula: `total_current_assets_FY2016/total_current_liabilities_FY2016`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| total_current_assets_FY2016 | Total current assets | 1001425 | USD_THOUSANDS | 67 |
| total_current_liabilities_FY2016 | Total current liabilities | 577464 | USD_THOUSANDS | 67 |
| (extra) | Total assets | 1211362 | USD_THOUSANDS | 67 |
| (extra) | Total liabilities | 635209 | USD_THOUSANDS | 67 |

## financebench_id_04672 · 3M_2018_10K

Assume that you are a public equities analyst. Answer the following question by primarily using information that is shown in the balance sheet: what is the year end FY2018 net PPNE for 3M? Answer in USD billions.

- Answer `$8.70`, computed `8.7380` USD_BILLIONS: pass
- Formula: `net_ppe_FY2018`
- Split: dirty (net_ppe_FY2018: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| net_ppe_FY2018 | Property, plant and equipment net | 8738 | USD_MILLIONS | 57 |
| (extra) | Property, plant and equipment | 24873 | USD_MILLIONS | 57 |
| (extra) | Total assets | 36500 | USD_MILLIONS | 57 |

## financebench_id_04700 · MICROSOFT_2016_10K

What is the FY2016 COGS for Microsoft? Please state answer in USD millions. Provide a response to the question by primarily using the statement of income.

- Answer `$32780.00`, computed `32780.0000` USD_MILLIONS: pass
- Formula: `cogs_FY2016`
- Split: dirty (cogs_FY2016: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2016 | Total cost of revenue | 32780 | USD_MILLIONS | 51 |
| (extra) | Total revenue | 85320 | USD_MILLIONS | 51 |
| (extra) | Gross margin | 52540 | USD_MILLIONS | 51 |
| (extra) | Operating income | 20182 | USD_MILLIONS | 51 |

## financebench_id_04735 · ADOBE_2015_10K

You are an investment banker and your only resource(s) to answer the following question is (are): the statement of financial position and the cash flow statement. Here's the question: what is the FY2015 operating cash flow ratio for Adobe? Operating cash flow ratio is defined as: cash from operations / total current liabilities. Round your answer to two decimal places.

- Answer `0.66`, computed `0.6639` RATIO: pass
- Formula: `cash_from_operations_FY2015/total_current_liabilities_FY2015`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| total_current_liabilities_FY2015 | Total current liabilities | 2213556 | USD_THOUSANDS | 58 |
| (extra) | Total current assets | 4821892 | USD_THOUSANDS | 58 |
| cash_from_operations_FY2015 | Net cash provided by operating activities | 1469502 | USD_THOUSANDS | 62 |
| (extra) | Net income | 629551 | USD_THOUSANDS | 62 |

## financebench_id_04784 · WALMART_2019_10K

Based on the information provided primarily in the statement of income, what is the FY2018 - FY2019 change in unadjusted operating income % margin for Walmart? Answer in units of percents and round to one decimal place.

- Answer `0.2%`, computed `0.1838` PERCENT: pass
- Formula: `(operating_income_FY2019/revenue_FY2019 - operating_income_FY2018/revenue_FY2018)*100`
- Split: dirty (operating_income_FY2018: SOURCE_CONFLICT, ledger now {'value': '21669', 'unit': 'USD_MILLIONS', 'label': 'Operating income', 'fiscal_period': 'FY2018'})

| key | label | value | unit | page |
|---|---|---|---|---|
| operating_income_FY2019 | Operating income | 21957 | USD_MILLIONS | 47 |
| operating_income_FY2018 | Operating income | 20437 | USD_MILLIONS | 47 |
| revenue_FY2019 | Total revenues | 514405 | USD_MILLIONS | 47 |
| revenue_FY2018 | Total revenues | 500343 | USD_MILLIONS | 47 |
| (extra) | Net sales | 510329 | USD_MILLIONS | 47 |
| (extra) | Cost of sales | 385301 | USD_MILLIONS | 47 |

## financebench_id_04854 · GENERALMILLS_2020_10K

According to the information provided in the statement of cash flows, what is the FY2020 free cash flow (FCF) for General Mills? FCF here is defined as: (cash from operations - capex). Answer in USD millions.

- Answer `$3215.00`, computed `3215.4000` USD_MILLIONS: pass
- Formula: `cash_from_operations_FY2020 - capex_FY2020`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| cash_from_operations_FY2020 | Net cash provided by operating activities | 3676.2 | USD_MILLIONS | 51 |
| capex_FY2020 | Purchases of land, buildings, and equipment | -460.8 | USD_MILLIONS | 51 |
| (extra) | Depreciation and amortization | 594.7 | USD_MILLIONS | 51 |
| (extra) | Dividends paid | -1195.8 | USD_MILLIONS | 51 |

## financebench_id_04980 · PEPSICO_2021_10K

What is the FY2021 capital expenditure amount (in USD billions) for PepsiCo? Respond to the question by assuming the perspective of an investment analyst who can only use the details shown within the statement of cash flows.

- Answer `$4.60`, computed `4.6250` USD_BILLIONS: **FAIL** self-check: computed 4.6250, answer $4.60
- Formula: `capex_FY2021`
- Split: dirty (capex_FY2021: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| capex_FY2021 | Capital spending | -4625 | USD_MILLIONS | 62 |
| (extra) | Net Cash Provided by Operating Activities | 11616 | USD_MILLIONS | 62 |
| (extra) | Depreciation and amortization | 2710 | USD_MILLIONS | 62 |

## financebench_id_05718 · AMERICANWATERWORKS_2020_10K

How much (in USD billions) did American Water Works pay out in cash dividends for FY2020? Compute or extract the answer by primarily using the details outlined in the statement of cash flows.

- Answer `$0.40`, computed `0.3890` USD_BILLIONS: **FAIL** self-check: computed 0.3890, answer $0.40
- Formula: `dividends_paid_FY2020`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| dividends_paid_FY2020 | Dividends paid | -389 | USD_MILLIONS | 85 |
| (extra) | Capital expenditures | -1822 | USD_MILLIONS | 85 |
| (extra) | Net cash provided by operating activities | 1426 | USD_MILLIONS | 85 |

## financebench_id_05915 · CVSHEALTH_2018_10K

What is the FY2018 fixed asset turnover ratio for CVS Health? Fixed asset turnover ratio is defined as: FY2018 revenue / (average PP&E between FY2017 and FY2018). Round your answer to two decimal places. Calculate what was asked by utilizing the line items clearly shown in the P&L statement and the balance sheet.

- Answer `17.98`, computed `17.9824` RATIO: pass
- Formula: `revenue_FY2018/((net_ppe_FY2017 + net_ppe_FY2018)/2)`
- Split: dirty (revenue_FY2018: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2018 | Total revenues | 194579 | USD_MILLIONS | 301 |
| (extra) | Operating income | 4021 | USD_MILLIONS | 301 |
| net_ppe_FY2018 | Property and equipment, net | 11349 | USD_MILLIONS | 303 |
| net_ppe_FY2017 | Property and equipment, net | 10292 | USD_MILLIONS | 303 |
| (extra) | Total assets | 196456 | USD_MILLIONS | 303 |

## financebench_id_06247 · WALMART_2018_10K

What is FY2018 days payable outstanding (DPO) for Walmart? DPO is defined as: 365 * (average accounts payable between FY2017 and FY2018) / (FY2018 COGS + change in inventory between FY2017 and FY2018). Round your answer to two decimal places. Please base your judgments on the information provided primarily in the statement of financial position and the P&L statement.

- Answer `42.69`, computed `42.6942` RATIO: pass
- Formula: `365*((accounts_payable_FY2017 + accounts_payable_FY2018)/2)/(cogs_FY2018 + (inventory_FY2018 - inventory_FY2017))`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2018 | Cost of sales | 373396 | USD_MILLIONS | 56 |
| (extra) | Total revenues | 500343 | USD_MILLIONS | 56 |
| inventory_FY2018 | Inventories | 43783 | USD_MILLIONS | 58 |
| inventory_FY2017 | Inventories | 43046 | USD_MILLIONS | 58 |
| accounts_payable_FY2018 | Accounts payable | 46092 | USD_MILLIONS | 58 |
| accounts_payable_FY2017 | Accounts payable | 41433 | USD_MILLIONS | 58 |
| (extra) | Receivables, net | 5614 | USD_MILLIONS | 58 |

## financebench_id_06272 · COCACOLA_2022_10K

What is Coca Cola's FY2022 dividend payout ratio (using total cash dividends paid and net income attributable to shareholders)? Round answer to two decimal places. Answer the question asked by assuming you only have access to information clearly displayed in the cash flow statement and the income statement.

- Answer `0.8`, computed `0.7982` RATIO: pass
- Formula: `dividends_paid_FY2022/net_income_FY2022`
- Split: dirty (net_income_FY2022: SOURCE_CONFLICT, ledger now {'value': '9990', 'unit': 'USD_MILLIONS', 'label': 'Net Income Attributable to Shareowners of The Coca-Cola Company', 'fiscal_period': 'FY2022'})

| key | label | value | unit | page |
|---|---|---|---|---|
| net_income_FY2022 | Net Income Attributable to Shareowners of The Coca-Cola Company | 9542 | USD_MILLIONS | 62 |
| (extra) | Consolidated Net Income | 9571 | USD_MILLIONS | 62 |
| dividends_paid_FY2022 | Dividends | -7616 | USD_MILLIONS | 65 |
| (extra) | Net Cash Provided by Operating Activities | 11018 | USD_MILLIONS | 65 |

## financebench_id_06655 · AMAZON_2017_10K

What is Amazon's FY2017 days payable outstanding (DPO)? DPO is defined as: 365 * (average accounts payable between FY2016 and FY2017) / (FY2017 COGS + change in inventory between FY2016 and FY2017). Round your answer to two decimal places. Address the question by using the line items and information shown within the balance sheet and the P&L statement.

- Answer `93.86`, computed `93.8578` RATIO: pass
- Formula: `365*((accounts_payable_FY2016 + accounts_payable_FY2017)/2)/(cogs_FY2017 + (inventory_FY2017 - inventory_FY2016))`
- Split: dirty (cogs_FY2017: SCHEMA_DRIFT, ledger now {'value': '111934', 'unit': 'USD_THOUSANDS', 'label': 'Cost of sales', 'fiscal_period': 'FY2017'})

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2017 | Cost of sales | 111934 | USD_MILLIONS | 37 |
| (extra) | Total net sales | 177866 | USD_MILLIONS | 37 |
| inventory_FY2016 | Inventories | 11461 | USD_MILLIONS | 39 |
| inventory_FY2017 | Inventories | 16047 | USD_MILLIONS | 39 |
| accounts_payable_FY2016 | Accounts payable | 25309 | USD_MILLIONS | 39 |
| accounts_payable_FY2017 | Accounts payable | 34616 | USD_MILLIONS | 39 |
| (extra) | Accounts receivable, net and other | 8339 | USD_MILLIONS | 39 |

## financebench_id_06741 · WALMART_2020_10K

What is the FY2018 - FY2020 3 year average unadjusted EBITDA % margin for Walmart? Define unadjusted EBITDA as unadjusted operating income + depreciation and amortization from the cash flow statement. Answer in units of percents and round to one decimal place. Calculate what was asked by utilizing the line items clearly shown in the P&L statement and the cash flow statement.

- Answer `6.2%`, computed `6.1852` PERCENT: pass
- Formula: `((operating_income_FY2018 + depreciation_amortization_FY2018)/revenue_FY2018 + (operating_income_FY2019 + depreciation_amortization_FY2019)/revenue_FY2019 + (operating_income_FY2020 + depreciation_amortization_FY2020)/revenue_FY2020)/3*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| operating_income_FY2020 | Operating income | 20568 | USD_MILLIONS | 50 |
| operating_income_FY2019 | Operating income | 21957 | USD_MILLIONS | 50 |
| operating_income_FY2018 | Operating income | 20437 | USD_MILLIONS | 50 |
| revenue_FY2020 | Total revenues | 523964 | USD_MILLIONS | 50 |
| revenue_FY2019 | Total revenues | 514405 | USD_MILLIONS | 50 |
| revenue_FY2018 | Total revenues | 500343 | USD_MILLIONS | 50 |
| (extra) | Net sales | 519926 | USD_MILLIONS | 50 |
| (extra) | Cost of sales | 394605 | USD_MILLIONS | 50 |
| depreciation_amortization_FY2020 | Depreciation and amortization | 10987 | USD_MILLIONS | 55 |
| depreciation_amortization_FY2019 | Depreciation and amortization | 10678 | USD_MILLIONS | 55 |
| depreciation_amortization_FY2018 | Depreciation and amortization | 10529 | USD_MILLIONS | 55 |
| (extra) | Net cash provided by operating activities | 25255 | USD_MILLIONS | 55 |

## financebench_id_07507 · ADOBE_2016_10K

What is Adobe's year-over-year change in unadjusted operating income from FY2015 to FY2016 (in units of percents and round to one decimal place)? Give a solution to the question by using the income statement.

- Answer `65.4%`, computed `65.3870` PERCENT: pass
- Formula: `(operating_income_FY2016 - operating_income_FY2015)/operating_income_FY2015*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| operating_income_FY2016 | Operating income | 1493602 | USD_THOUSANDS | 61 |
| operating_income_FY2015 | Operating income | 903095 | USD_THOUSANDS | 61 |
| (extra) | Total revenue | 5854430 | USD_THOUSANDS | 61 |
| (extra) | Gross profit | 5034522 | USD_THOUSANDS | 61 |
| (extra) | Net income | 1168782 | USD_THOUSANDS | 61 |

## financebench_id_07661 · BLOCK_2020_10K

Using the cash flow statement, answer the following question to the best of your abilities: how much did Block (formerly known as Square) generate in cash flow from operating activities in FY2020? Answer in USD millions.

- Answer `$382.00`, computed `381.6030` USD_MILLIONS: pass
- Formula: `cash_from_operations_FY2020`
- Split: dirty (cash_from_operations_FY2020: SOURCE_CONFLICT, ledger now {'value': '360729', 'unit': 'USD_THOUSANDS', 'label': 'Net cash provided by operating activities', 'fiscal_period': 'FY2020'})

| key | label | value | unit | page |
|---|---|---|---|---|
| cash_from_operations_FY2020 | Net cash provided by operating activities | 381603 | USD_THOUSANDS | 89 |
| (extra) | Depreciation and amortization | 84212 | USD_THOUSANDS | 89 |
| (extra) | Net income (loss) | 213105 | USD_THOUSANDS | 89 |

## financebench_id_07966 · ACTIVISIONBLIZZARD_2019_10K

What is the FY2017 - FY2019 3 year average of capex as a % of revenue for Activision Blizzard? Answer in units of percents and round to one decimal place. Calculate (or extract) the answer from the statement of income and the cash flow statement.

- Answer `1.9%`, computed `1.9144` PERCENT: pass
- Formula: `(capex_FY2017/revenue_FY2017 + capex_FY2018/revenue_FY2018 + capex_FY2019/revenue_FY2019)/3*100`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2019 | Total net revenues | 6489 | USD_MILLIONS | 69 |
| revenue_FY2018 | Total net revenues | 7500 | USD_MILLIONS | 69 |
| revenue_FY2017 | Total net revenues | 7017 | USD_MILLIONS | 69 |
| (extra) | Operating income | 1607 | USD_MILLIONS | 69 |
| capex_FY2019 | Capital expenditures | -116 | USD_MILLIONS | 72 |
| capex_FY2018 | Capital expenditures | -131 | USD_MILLIONS | 72 |
| capex_FY2017 | Capital expenditures | -155 | USD_MILLIONS | 72 |
| (extra) | Depreciation and amortization | 328 | USD_MILLIONS | 72 |
| (extra) | Net cash provided by operating activities | 1831 | USD_MILLIONS | 72 |

## financebench_id_08135 · AMAZON_2017_10K

What is Amazon's year-over-year change in revenue from FY2016 to FY2017 (in units of percents and round to one decimal place)? Calculate what was asked by utilizing the line items clearly shown in the statement of income.

- Answer `30.8%`, computed `30.7963` PERCENT: pass
- Formula: `(revenue_FY2017 - revenue_FY2016)/revenue_FY2016*100`
- Split: dirty (revenue_FY2017: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| revenue_FY2016 | Total net sales | 135987 | USD_MILLIONS | 37 |
| revenue_FY2017 | Total net sales | 177866 | USD_MILLIONS | 37 |
| (extra) | Net product sales | 118573 | USD_MILLIONS | 37 |
| (extra) | Operating income | 4106 | USD_MILLIONS | 37 |

## financebench_id_08286 · AMAZON_2019_10K

By drawing conclusions from the information stated only in the income statement, what is Amazon's FY2019 net income attributable to shareholders (in USD millions)?

- Answer `$11588.00`, computed `11588.0000` USD_MILLIONS: pass
- Formula: `net_income_FY2019`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| net_income_FY2019 | Net income | 11588 | USD_MILLIONS | 37 |
| (extra) | Operating income | 14541 | USD_MILLIONS | 37 |
| (extra) | Total net sales | 280522 | USD_MILLIONS | 37 |
| (extra) | Income before income taxes | 13976 | USD_MILLIONS | 37 |

## financebench_id_09724 · COCACOLA_2021_10K

What is Coca Cola's FY2021 COGS % margin? Calculate what was asked by utilizing the line items clearly shown in the income statement.

- Answer `39.7%`, computed `39.7284` PERCENT: pass
- Formula: `cogs_FY2021/revenue_FY2021*100`
- Split: dirty (revenue_FY2021: SCHEMA_DRIFT, ledger now {'value': '38655', 'unit': 'USD_THOUSANDS', 'label': 'Net Operating Revenues', 'fiscal_period': 'FY2021'})

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2021 | Cost of goods sold | 15357 | USD_MILLIONS | 61 |
| revenue_FY2021 | Net Operating Revenues | 38655 | USD_MILLIONS | 61 |
| (extra) | Gross Profit | 23298 | USD_MILLIONS | 61 |
| (extra) | Operating Income | 10308 | USD_MILLIONS | 61 |

## financebench_id_10130 · CORNING_2020_10K

Based on the information provided primarily in the balance sheet and the statement of income, what is FY2020 days payable outstanding (DPO) for Corning? DPO is defined as: 365 * (average accounts payable between FY2019 and FY2020) / (FY2020 COGS + change in inventory between FY2019 and FY2020). Round your answer to two decimal places.

- Answer `63.86`, computed `63.8634` RATIO: pass
- Formula: `365*((accounts_payable_FY2019 + accounts_payable_FY2020)/2)/(cogs_FY2020 + (inventory_FY2020 - inventory_FY2019))`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2020 | Cost of sales | 7772 | USD_MILLIONS | 69 |
| (extra) | Net sales | 11303 | USD_MILLIONS | 69 |
| inventory_FY2020 | Inventories, net | 2438 | USD_MILLIONS | 71 |
| inventory_FY2019 | Inventories, net | 2320 | USD_MILLIONS | 71 |
| accounts_payable_FY2020 | Accounts payable | 1174 | USD_MILLIONS | 71 |
| accounts_payable_FY2019 | Accounts payable | 1587 | USD_MILLIONS | 71 |
| (extra) | Total current assets | 8004 | USD_MILLIONS | 71 |

## financebench_id_10136 · GENERALMILLS_2022_10K

We want to calculate a financial metric. Please help us compute it by basing your answers off of the cash flow statement and the income statement. Here's the question: what is the FY2022 retention ratio (using total cash dividends paid and net income attributable to shareholders) for General Mills? Round answer to two decimal places.

- Answer `0.54`, computed `0.5403` RATIO: pass
- Formula: `1 - dividends_paid_FY2022/net_income_FY2022`
- Split: dirty (net_income_FY2022: SCHEMA_DRIFT, ledger now {'value': '2707.3', 'unit': 'USD_THOUSANDS', 'label': 'Net earnings attributable to General Mills', 'fiscal_period': 'FY2022'})

| key | label | value | unit | page |
|---|---|---|---|---|
| net_income_FY2022 | Net earnings attributable to General Mills | 2707.3 | USD_MILLIONS | 44 |
| (extra) | Net sales | 18992.8 | USD_MILLIONS | 44 |
| dividends_paid_FY2022 | Dividends paid | -1244.5 | USD_MILLIONS | 48 |
| (extra) | Net cash provided by operating activities | 3316.1 | USD_MILLIONS | 48 |

## financebench_id_10285 · BOEING_2018_10K

We need to calculate a financial metric by using information only provided within the balance sheet. Please answer the following question: what is Boeing's year end FY2018 net property, plant, and equipment (in USD millions)?

- Answer `$12645.00`, computed `12645.0000` USD_MILLIONS: pass
- Formula: `net_ppe_FY2018`
- Split: dirty (net_ppe_FY2018: SCHEMA_DRIFT, ledger now {'value': '12645', 'unit': 'USD_MILLIONS', 'label': 'Net fixed assets', 'fiscal_period': 'FY2018'})

| key | label | value | unit | page |
|---|---|---|---|---|
| net_ppe_FY2018 | Property, plant and equipment, net | 12645 | USD_MILLIONS | 51 |
| (extra) | Total current assets | 87830 | USD_MILLIONS | 51 |
| (extra) | Inventories | 62567 | USD_MILLIONS | 51 |
| (extra) | Total assets | 117359 | USD_MILLIONS | 51 |

## financebench_id_10420 · AES_2022_10K

Based on the information provided primarily in the statement of financial position and the statement of income, what is AES's FY2022 return on assets (ROA)? ROA is defined as: FY2022 net income / (average total assets between FY2021 and FY2022). Round your answer to two decimal places.

- Answer `-0.02`, computed `-0.0153` RATIO: pass
- Formula: `net_income_FY2022/((total_assets_FY2021 + total_assets_FY2022)/2)`
- Split: clean

| key | label | value | unit | page |
|---|---|---|---|---|
| total_assets_FY2022 | Total assets | 38363 | USD_MILLIONS | 129 |
| total_assets_FY2021 | Total assets | 32963 | USD_MILLIONS | 129 |
| (extra) | Total current assets | 7643 | USD_MILLIONS | 129 |
| net_income_FY2022 | Net income (loss) attributable to The AES Corporation | -546 | USD_MILLIONS | 131 |
| (extra) | Total revenue | 12617 | USD_MILLIONS | 131 |

## financebench_id_10499 · KRAFTHEINZ_2019_10K

What is Kraft Heinz's FY2019 inventory turnover ratio? Inventory turnover ratio is defined as: (FY2019 COGS) / (average inventory between FY2018 and FY2019). Round your answer to two decimal places. Please base your judgments on the information provided primarily in the balance sheet and the P&L statement.

- Answer `6.25`, computed `6.2472` RATIO: pass
- Formula: `cogs_FY2019/((inventory_FY2018 + inventory_FY2019)/2)`
- Split: dirty (inventory_FY2019: SILENT_OMISSION, ledger now None)

| key | label | value | unit | page |
|---|---|---|---|---|
| cogs_FY2019 | Cost of products sold | 16830 | USD_MILLIONS | 49 |
| (extra) | Net sales | 24977 | USD_MILLIONS | 49 |
| inventory_FY2019 | Inventories | 2721 | USD_MILLIONS | 51 |
| inventory_FY2018 | Inventories | 2667 | USD_MILLIONS | 51 |
| (extra) | Trade payables | 4003 | USD_MILLIONS | 51 |
