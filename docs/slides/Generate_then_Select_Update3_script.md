# Talk script: Generate-then-Select, Update 3 (Minyan Xu)

Seven slides, 1004 words: about 7 minutes at 140 words a minute. The same text is in each slide’s speaker notes.

## 01 Recap: Recap: The Model Picks Authors It Cannot Name

*About 1 min*

Let me start with a short recap, because everything today builds on it. We give Qwen3-32B a paper’s title and year and ask who wrote it. Asked openly, it gets most authors right for only about 2 percent of papers.

But if we show it four author lists, it picks the true one for 70 percent of papers. The team calls these papers known: the model seems to hold the answer but cannot write it down.

My track tries to get those names out using only the model’s outputs: ask fifty times, and keep the names that come back again and again. Last time I showed that this names 29 percent more true authors and invents 80 percent fewer names.

Since then I asked three questions. Is the known label real? Does it matter how we ask? And can we pick the true author better than by counting?

## 02 None of the above: Is “Known” Real? Adding “None of the Above”

*About 1 min*

First, is known real? If the model truly knows a paper, it should also notice when the true list is missing. So I added a fourth option, none of the above, and ran two checks.

In check one the true list is there, and the model should pick it. In check two I remove the true list, so the right answer is none of the above.

Look at the bars. In check one the model picks the true list in 58 percent of questions, but in 37 percent it says none, although the truth is right there. In check two it correctly says none in 72 percent, but in 28 percent it accepts a wrong list.

Now take the 6,179 known papers. Only 49 percent of them pass both checks. So about half of known is solid, and for the other half the model is not sure.

## 03 Test design: A Leak in the Original Paper’s Hard Test

*About 1.25 min*

Second, a problem in how hard tests are built. The original paper’s hardest test keeps the true list and replaces one author with a real collaborator. Here is a famous example, the LeNet paper.

On the left is the original design: each wrong list swaps a different author. Notice that every name in the true list also appears in the other lists, and it is the only list like that. A model can find it by comparing the options, without knowing the paper. And it does: even when we show another paper’s title, 41 percent of papers still pass.

On the right is our fix: every wrong list swaps the same position, so the four lists differ in exactly one name. With another paper’s title, only 15 percent pass, which is our floor.

And with the right title, only 36 percent pass instead of 65. So the model often knows the group, but not exactly who wrote this paper.

## 04 Strict label: How Many Papers Does the Model Really Know?

*About 1 min*

Putting the checks together: how many papers does the model really know?

On the team test, 6,179 papers are known. About half of them, 3,019, also pass both none-of-the-above checks. If we require a paper to pass every difficulty level I built, including the swap test and the model’s own wrong answers, 1,568 remain. And 1,075 pass everything.

On the right you see this by citations. The upper line is the team test, the lower line is every level. For the least-cited papers, recognition falls from 46 percent to 7 percent. Even for the most-cited papers it is 70 percent, not 100.

This matters for all of us, because every method is evaluated on the known papers. My suggestion is to report results on both the normal and the strict label.

## 05 How we ask: Does It Matter How We Ask? Choosing Beats Probability

*About 1.25 min*

Third question: does it matter how we ask? I took the same true and wrong lists and tested them in three ways. One, choose: which of these four lists is right? Two, yes or no: is this list right, one list at a time. Three, probability: we ask nothing, and measure how likely the model is to write this list itself.

The score is how often the true list beats a wrong one; 50 percent is a coin flip.

When the wrong lists come from other papers, all three work, and choosing is best at 90 percent. But look at the right group, where the wrong lists are the model’s own wrong answers. Probability drops to 57 percent, almost a coin flip, because the model finds its own mistakes as likely as the truth. Choosing still reaches 71 percent.

So recognition holds information that generation probability does not. That is exactly why our method generates first and selects afterwards.

## 06 Selection: Picking the True Author: Counting Plus a Reverse Check

*About 1 min*

Last, the selection step itself. For each paper I take the ten names that the fifty samples give most often, and I ask which score best separates true authors from invented names.

Counting, how many samples name the candidate, gets 74 percent. Asking the model, is X an author, is worse, at 60. The probability of writing the name is 69, and correcting it for common names makes it worse, not better.

The interesting one is the reverse check. Instead of going from the title to the author, I write the author first, as in a reference list, and measure how likely the model is to continue with this paper’s title.

Alone it gets 64, but it is the only score that adds to counting. Together they reach 77 percent, and the top pick is a true author four points more often.

## 07 Summary: What We Learned and What Comes Next

*About 1 min*

To sum up. One: known is smaller than it looks, 6,179 papers on the team test but 1,568 under strict checks.

Two: the model can recognize what its own probability cannot tell, which supports generating first and selecting second.

Three: the best selector so far is counting plus the reverse check.

On the plan: the harder recognition test, the failure split and the selection scores are done. Next I will try ways to reach more true authors per token, such as asking for authors not yet named. And I will rerun everything on the team’s shared test papers, so that the three methods can be compared on the same papers in the draft due November 30. Thank you.
