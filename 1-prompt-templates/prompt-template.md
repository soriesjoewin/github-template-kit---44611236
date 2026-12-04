# Prompt 01: Roadmap to Become an AI Engineer

**Task:** Get a clear, step-by-step roadmap to become an AI engineer as a beginner.

## Weak prompt (before)
```
Give me a roadmap to become an AI engineer
```

## Improved prompt (after)
```
ROLE: You are a senior AI engineer and career mentor who guides beginners.
TASK: Create a step-by-step roadmap to become an AI engineer in 12 months.
CONTEXT: I am a student with basic Python knowledge. I can study 2 hours per day.
I have built small projects like a chatbot and an image classifier.
INSTRUCTIONS / CONSTRAINTS: Maximum 500 words. Explain every term in simple words.
Recommend only free or low-cost resources. Don't promise jobs or salaries.
Include one portfolio project for each phase.
FORMAT / AUDIENCE / TONE: Month-wise table (Phase, Skills, Resources, Project),
then a short list of 5 common mistakes to avoid. Friendly, motivating, beginner-level tone.
```

## Scores (1 to 5)
| Tool    | Version | Relevance | Format | Tone | Accuracy |
|---------|---------|-----------|--------|------|----------|
| ChatGPT | before  |      4     |   2     |  3    |    3  |
| ChatGPT | after   |      5     |   5     |  5    |    5  |
| Gemini  | before  |      4     |   3     |  4    |    5  |
| Gemini  | after   |      5     |   5     |  5    |    5  |
| Claude  | before  |      3     |   4     |  3    |    4  |
| Claude  | after   |      5     |   4     |  5    |    4  |
| Copilot | before  |            |         |       |       |
| Copilot | after   |            |         |       |       |

## Failure observed
ChatGPT: The initial prompt produced a generic roadmap without considering my skill level, available study time, or learning preferences. It also lacked a clear structure, specific resources, and practical project recommendations.

Gemini: In Turn 1 (Generic Prompt): The response lacked user personalization (ignoring background, time budget, and cost constraints), used excessive technical jargon without plain-language definitions, and missed a strict word-count or single-table layout because no constraints were specified. 
In Turn 3 (Self-Evaluation): Asking the model to grade its own previous outputs introduced self-serving bias, resulting in inflated scores (5/5 across every category) rather than an objective, independent assessment.

Claude: Word limit: It probably went over the 500-word maximum, so I should have counted the words before sending.
Unexplained terms: I used scikit-learn, Hugging Face Spaces, Render and GitHub without explaining them, even though you asked for every term to be explained simply.
Extra section: I added "Last tips," which you didn't ask for.
Before version: It ignored your background, your 2 hours a day, and the 12-month limit, so it was generic.

## Change made
ChatGPT: Added specific context about my Python knowledge, existing projects, and daily study time. Also included clear instructions for a 12-month roadmap, free resources, a month-wise table, and five common mistakes to avoid.

Gemini: Added Structured Prompt Engineering (RTF + C): Replaced the vague, one-line request ("Give me a roadmap...") with explicit Role, Task, Context, Instructions/Constraints, and Format/Audience/Tone parameters.

Key Improvements Applied:

Anchored the timeline to a 12-month, 2-hour/day schedule tailored to a student with basic Python, chatbot, and classifier experience.

Enforced a 500-word limit, free/low-cost resources, plain-language term definitions, and no job/salary promises.

Standardized the output into a month-wise roadmap table with a portfolio project per phase, followed by 5 common beginner mistakes.

Claude: The word limit now covers the table too, so the answer can't go over by counting only the prose.
Named tools must be explained, which closes the gap I missed before.
"No extra sections" blocks additions like "Last tips."
The final check makes me verify the limits before sending.

## Result after change
ChatGPT: Improved
Gemini: Improved
Claude: Improved

## Honest conclusion
ChatGPT: The improved prompt generated a more relevant, structured, and practical roadmap by providing clear instructions and personal context. This shows that specific prompts produce better results than vague prompts. However, the output still requires human review to ensure accuracy and feasibility.

Gemini: Why the structured prompt worked: Replacing a vague one-line query with explicit Role, Task, Context, Constraints, and Format rules eliminates ambiguity and forces the model onto a specific, tailored reasoning path instead of a generic average response.   Where the real gain came from: Adding personal context (basic Python, 2 hours/day, prior mini-projects) and hard boundaries (under 500 words, free/low-cost resources, plain-language definitions, month-wise table) turned a broad overview into a practical, actionable plan.   
Key limitation to keep in mind: Prompt structure controls presentation, depth, and relevance, not independent verification—asking the same AI to grade its own work introduces self-evaluation bias, so human review or external checks remain essential.

Claude: The structured prompt clearly beat the generic one on relevance and tone. Adding a role, your background, a time budget, and a format made the roadmap fit you instead of anyone.
