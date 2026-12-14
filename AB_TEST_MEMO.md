# A/B Test Memo: One-Page Checkout

**For:** Mr. Senthil Kumar, Nesavu Handlooms
**Source:** every number below is printed by `python abtest.py`.

## 1. Question

Did the new one-page checkout (group B) make more website visitors place an order than the old checkout (group A) during the 4-week August 2025 test?

## 2. Was the test fair and big enough?

Yes. 12,018 visitors saw the old page and 11,982 saw the new one. The split check (SRM p-value 0.8162) shows nothing wrong with how visitors were divided; a value below 0.01 would have meant a broken split. To spot a rise from 4.0% to 4.8% we needed 10,317 visitors per group, and we had more than 11,900 in each, so the test was big enough.

## 3. Results

| Measure | Old (A) | New (B) | Difference | Evidence |
|---|---|---|---|---|
| Visitors who ordered | 3.88% | 4.63% | +0.75 points (95% CI +0.24 to +1.27) | z = 2.896, p = 0.0038 |
| Revenue per visitor | Rs 78.45 | Rs 81.56 | +Rs 3.11 | Welch p = 0.5886 (not clear) |

More people buy with the new checkout, and the whole range of likely values is above zero. But the extra Rs 3.11 per visitor could easily be chance, because buyers on the new page spend a little less per order.

## 4. Segments

| Device | Old (A) | New (B) | Difference | p-value | After Bonferroni (3 devices) |
|---|---|---|---|---|---|
| Android | 3.43% | 4.70% | +1.26 points | 0.0001 | 0.0003 |
| Desktop | 4.46% | 5.29% | +0.83 points | 0.1343 | 0.4029 |
| iOS | 4.63% | 3.31% | -1.32 points | 0.0384 | 0.1152 |

Android shows a strong, reliable gain. iOS looks worse (p = 0.0384), but we looked at three devices, so one of them can look "significant" by luck. After correcting for that (Bonferroni) iOS has p = 0.1152, which is not reliable. Desktop is positive but not clear either.

## 5. Recommendation

Switch all visitors to the new one-page checkout. It converts better overall, the test was fair and large enough, and the gain is clear on Android, the biggest group. Do not keep the old page only for iOS based on this test. Instead, keep watching iOS: if its conversion stays lower for several more weeks, test an iOS-specific fix. Next, measure revenue per order and returns (not only conversion), so we know whether the new page brings smaller baskets.

## 6. Limits

- The revenue difference is not statistically clear, so we cannot promise more money, only more orders.
- iOS has only 1,900 and 1,871 visitors; the segment result is weak evidence either way.
- The test ran for 4 weeks in August, so it may not hold during festival weeks such as Deepavali or Pongal.
- We decided to stop at 4 weeks in advance. Checking the p-value every day and stopping the first time it dips below 0.05 ("peeking") would produce false wins far more often than 5% of the time.
