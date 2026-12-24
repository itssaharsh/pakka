# Pakka: which of Patram's numbers can you use without checking?

BharatGen Patram 1.5 hackathon, Track 3, "Zero silent errors". Code, saved answers and the full test plan: [README](README.md), [EVALUATION](EVALUATION.md).

## What it found

Open Food Facts is a public food database that volunteers fill in by hand. We compared the numbers Pakka accepts from packet photos with what is typed there. **On 31 packets the typed entry is wrong: the packet in the database's own photo prints another number.** A packet with 2.7 g of fibre has 27 g. A buttermilk with 1.3 g of protein has 40 g, taken from the calcium row. On a bag of potato chips the numbers for 20 g stand where those for 100 g belong. This is a use of Pakka, not a test result. Two AI agents read each photo without seeing the typed number. We did not count small differences, other recipes or unclear prints, and changed nothing on the site. Its own checks already doubted a number on 16 of the 31 packets.

## The problem

Someone types labels into a food database or a shop. A reader like Patram 1.5 could do most of it. But a wrong number looks as good as a right one, so either a person checks everything or errors slip in.

Patram's own confidence does not settle it. A bottle in our test says PER 100 ML. Patram put all six numbers under "per serving", whichever way we asked, and was at least 99.9% sure of each. The calories still follow from fat, carbohydrate and protein. Every number is right, and every one is in the wrong place.

Pakka gives each number one status: **accept**, **send for review** with the reason, or **abstain**, because it is not printed or cannot be read. The bottle goes to a person: "the packet's own heading reads 'per 100 ml'".

## How it decides

Patram 1.5 7B does all the reading. Plain code decides. Patram is unchanged.

1. **Ask twice.** The second question goes from the last row to the first, with the columns swapped.
2. **Use the packet's own sums.** Calories against fat, carbohydrate and protein, kJ against kcal, a part against its whole, one column against the other. These sums are known, and Open Food Facts already flags some of them. Using them to decide which of Patram's answers need a person is our part.
3. **Look closer.** Where a sum fails or the readings differ, that part is cut out, enlarged and read again.
4. **Ask what each column is for.** Without this question, 15.8% of what Pakka accepts on new Indian packets would be wrong, not 3.3% (worked out afterwards from the same answers).
5. **One accept line.** These signs and Patram's confidence give one score. The line was set so that at most 1% of accepted answers would be wrong, and committed before the test pages were read.

## Results

| Test packets, read once | Patram alone, wrong | Its own confidence picks as many values, wrong | **Pakka, wrong among accepted** (95% range) | Printed values accepted |
|---|---|---|---|---|
| 158 packets, version 1 | 11.1% | 9.6% | **2.2%** (0.5 to 4.8) | 78.7% |
| 129 new Indian, version 2 | 39.8% | 31.1% | **3.3%** (0.6 to 7.6) | 51.9% |
| 108 other new, version 2 | 10.4% | 8.1% | **0.7%** (0.0 to 1.7) | 68.5% |
| 100 shop receipts, version 1 | 15.0% | 5.6% | **2.7%** (1.1 to 4.7) | 74.1% |

Version 2 adds two rules, so its numbers come only from packets nobody had opened. The chart shows version 1.

![Wrong answers against answers accepted, on the 158 test packets, version 1](results/heldout.png)

## Where it fails

- **We aimed at 1% and missed it.** Of version 1's 29 errors on the 158 packets, 14 are on one bag of rice whose table never says what amount its numbers are for. Pakka accepted them.
- **Our first check failed.** On 238 other pages 4.2% of the accepted answers were wrong, mostly numbers in the wrong column. We added question 4 and passed on 350 new packets before opening the test pages.
- **Version 1 was not fit for Indian packets.** On 106 of them 11.7% of the accepted answers were wrong, mostly because Patram returned an empty table and Pakka said "not printed". Version 2 does not believe an empty table, and sends a column to a person when no heading says what amount it is for. We wrote these rules down first and tested them once, on new packets.
- **Half the work stays.** On new Indian packets 51.9% of the values are accepted, and none on 47 of the 129 packets.
- **Some misreadings fool every check.** "6,9 g" came back as 6.99 in every way of asking.
- **It is slower.** Three to six questions a page instead of one: about half a minute for a nutrition table on an NVIDIA A10G.

## How the right answers were made

AI agents (Claude) read the photos without seeing Patram's answers. Other agents looked again at every value where the label and a reading differed. **No person has checked these labels.** All photos are public. All tables, both versions, the damaged copies and the full history are in [EVALUATION](EVALUATION.md).

## Next

A person checks a sample of the labels and the finds. Then Indian scripts, and other papers that carry their own sums, such as bills.
