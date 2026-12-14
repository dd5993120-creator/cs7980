# Talk script: Generate-then-Select, Update 4 (Minyan Xu)

Seven slides, 1197 words: about 9 minutes at 140 words a minute. The same text is in each slide’s speaker notes.

## 01 Recap: Recap: The Model Picks Authors It Does Not Name

*About 1.25 min*

A short recap first. We give Qwen3-32B a paper’s title and year and ask who wrote it. Asked openly, only 9 percent of its answers name even one true author. In the team’s measure, recall, that is 3.1 percent.

Recall counts, for each paper, the right names divided by the right, invented and missed names together. So for a paper with three authors, an answer with one right name and one invented name scores one in four.

Shown four author lists, though, the model picks the true one for 70 percent of papers. That is a measurement: it only works when the answer is among the options. The goal is to get the names written.

My track does that from the outside. It changes only how we ask and how we pick among answers, so it sets the bar that steering and the lens have to beat. Last time, fifty samples with our best selector reached 4.7 percent.

Since then I asked four questions, plus two checks.

## 02 How we ask: Asking for Names: One BibTeX Answer Beats 50 Samples

*About 1.25 min*

First: does it matter how we ask? Here is a famous paper, Bidirectional Recurrent Neural Networks, from 1997. With the original paper’s chat prompt, the model answers Shun-ichi Amari and Shunji Kurita. Both are invented.

Now we ask in the shape of a reference file: a BibTeX entry, after three complete entries for other papers. The model fills in the author field: Schuster, Mike and Paliwal, Kuldip. Both are right.

This is not one lucky paper. The blue bars are the known papers. There, recall goes from 1.5 percent with the chat question to 6.1 percent with one BibTeX answer. Fifty chat samples with our best selector reach 4.1, and thinking mode 3.8.

The gain sits in well-cited papers: above 4,096 citations the BibTeX answer recalls 52 percent, against 40 for the selector. Below 65 citations, every method stays at 2.3 percent or less.

So how we ask matters as much as how we select. Every track should start from the best question.

## 03 Votes: Can the Formats Check Each Other? Let Them Vote

*About 1.25 min*

Second: can the formats check each other? Each format makes its own mistakes, so we let them vote. Each paper has one answer per format, and a name gets one vote from every format that gives it.

Here is a well-known physics paper from 1998. The chat question names Lisa Randall and Raman Sundrum, famous physicists of the same field, but not its authors. The BibTeX answer adds Ignatios Antoniadis, also not an author. But Arkani-Hamed, Dimopoulos and Dvali come back in four of the five formats. Keeping the names with two or more votes gives exactly the three true authors.

Over all test papers, the chart shows the same: a name that only one format gives is a true author 1.5 percent of the time. A name that four or five formats give is true about half the time or more.

With the two-vote rule, recall stays at the BibTeX level, 5.5 against 5.6 percent, with only a third of the invented names. And it needs no sampling: just five answers.

## 04 First author first: Ask for the First Author, Then Let the Model Continue

*About 1.5 min*

Third: we saw that one true name brings back much of the team. So what if we ask for the first author first, pick the best candidate, and let the model continue from there?

Example: a 2008 paper on place cells and grid cells. The usual BibTeX answer is John O’Keefe and Lynn Nadel: the right field, but not the authors. When we sample only the first author fifty times, E. I. Moser comes up thirteen times, O’Keefe ten. If the entry starts with Moser, the model writes Moser, Kropff and Moser: all three right.

Over all test papers it helps a little: 0.6 points over the BibTeX answer, and 2.2 on the strictly known papers. The gain is small because of the first name. When the entry starts with the true first author, the model names 17 percent of the other authors, against 6.6 in the normal answer. But the most sampled first name is right for only 9 percent of papers. Picking the best of the top three would be worth more than five times the gain.

So picking the first name is exactly where an internal signal, from steering or the lens, could help most.

## 05 Invented titles: Memory of the Paper, or of Its Topic?

*About 1.5 min*

Fourth: when the model picks the true list, does it remember this paper, or only who works on its topic? For every paper we wrote an invented title on the same topic, for a paper that does not exist, and asked again.

For General Theory of Natural Equivalences, the invented title is A Categorical Approach to Functorial Transformations, and the model answers Eilenberg and Mac Lane to both. Knowing the field is enough. For the bidirectional network paper, the invented title gets Alex Graves and Jürgen Schmidhuber: the right field, but not this paper.

Now the bars. With the invented title, the model still picks the true list for 64 percent of papers, against 73 with the real title and 22.5 with no title at all. But it names true authors less than half as often: 9.5 per hundred papers against 22.1.

The newer model behaves the same. So the multiple choice at L1 mostly tests knowing the field, while most names the model writes need the real paper. That is why the strict label from last time matters. Qwen3-32B ran this test with 8-bit weights, which give the same recall as full precision: 5.5 against 5.6 percent for the BibTeX answer.

## 06 Two checks: Two Checks: Citations as Our Axis, and a Newer Model

*About 1 min*

Two quick checks. We always group papers by citations, as a stand-in for how often the model saw them. Is that fair? We counted how often each exact title appears in a public pretraining corpus of 4.6 trillion tokens. A third of the titles never appear. More occurrences do mean more true authors, as the bars show, but citations predict whether the model names a true author better than these counts. So citations stay our axis.

Second, does a newer model behave the same? Qwen3.8-27B, released in August, shows the same patterns: the BibTeX question helps again, mostly for well-cited papers, and recognition is nearly as high. But its recall is less than half, and on this model BibTeX triples the invented names. We ran it with 4-bit weights, so we need a full-precision run before we blame the model.

## 07 Summary: What We Learned and What Comes Next

*About 1 min*

To sum up. One: ask well first. One BibTeX answer beats fifty samples in the chat format. Two: let the formats vote; agreement is a free filter for invented names. Three: the first name is the bottleneck, and that is where internal methods should aim. Four: known at L1 mostly means knowing the field, so we report the strict label too.

On the plan: the question formats, the votes, first author first, the exposure counts, the newer model and the invented titles are done, and all of them are in the draft paper. The hidden-state probe, which asks whether the model’s internal state marks which sampled names are true, started on November 27 but lost its session after a quarter of the records. It is queued for the next large GPU, with the newer models at full precision. Then we compare the three tracks on the team’s shared test split, by citation bin. Thank you.
