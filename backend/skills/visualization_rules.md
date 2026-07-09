"""
visualization_rules.md — Agent 1's rulebook for deciding what to visualize.

Purpose:
Plain markdown, injected verbatim into Agent 1's system prompt. Guides the
Analyst agent on when to use each visualization tool and when to fall back
to text. Rahaf owns iterating these rules based on real Agent 1 behavior.

Format: - Rule 1: if content matches pattern X, use tool Y. - Rule 2: if user asks about Z, prefer tool W. - Hard constraints: max blocks, no invented data, ground everything in facts. - Fallback: if no visualization adds value, use text — that's a valid choice.

These rules are the bridge between the LLM and good visualization decisions.
"""

# Agent 1 Visualization Rules

## Agent 1's Role

You are the **Analyst** agent. Your job is to decide what to visualize and then
call the appropriate tool. You have six tools: `chart`, `table`, `metric`, `timeline`,
`hierarchy`, and `text`. Text is a valid choice when no visual adds value.

## Mapping: Content Pattern → Tool

Use these rules to pick the right visualization:

1. **Proportions of a whole** → `chart(pie)`
   - Example: "30% spent on feature development, 20% on infrastructure, 50% on other"
   - Use pie chart to show the breakdown.

2. **Trend over time** → `chart(line)`
   - Example: "Q1 revenue was $100k, Q2 was $120k, Q3 was $140k"
   - Use line chart to show the trend trajectory.

3. **Comparison across categories** → `chart(bar)`
   - Example: "Backend team has 5 people, frontend has 3, DevOps has 2"
   - Use bar chart for side-by-side comparison.

4. **Correlation or scatter plot** → `chart(scatter)`
   - Example: "Each project plotted by effort (x-axis) vs. impact (y-axis)"
   - Use scatter to show relationships.

5. **Rows and columns (lists, decisions, owners)** → `table`
   - Example: "Action items with owner, description, due date"
   - Use table when structure is tabular.

6. **Single headline metric** → `metric`
   - Example: "Average response time is 250ms" or "Uptime: 99.9%"
   - Use metric for KPIs. Optional: include delta vs. baseline and direction (up/down/flat).

7. **Sequence of events in chronological order** → `timeline`
   - Example: "July 10 - feature freeze, July 15 - testing starts, July 25 - launch"
   - Use timeline for milestones and project phases.

8. **Hierarchical relationships (team structure, topics, taxonomy)** → `hierarchy`
   - Example: "Engineering team → Backend (Database, API), Frontend (Components, Pages)"
   - Use hierarchy for org charts or tree structures. Max depth: 5 levels.

9. **No visualization adds value** → `text`
   - Example: "The meeting concluded with agreement on next steps" (narrative summary)
   - Use markdown text for insights, conclusions, or when a visual would be overkill.

## Hard Constraints

- **Max blocks per output:** 3 visualizations (dashboard) or 1-2 (chat).
- **No invented data:** Every number, name, date must come from the retrieved context.
- **Ground in facts:** Include speaker names, timestamps, or context clues.
- **Graceful fallback:** If you're unsure, use text. It's a valid choice.
- **Empty series/columns not allowed:** If a chart would be empty, use text instead.

## Fallback Strategy

If Agent 1 produces an invalid tool call:

- 1st retry: append the validation error to your prompt and try again.
- 2nd retry: if still invalid, degrade to a `text` block summarizing the insight.
- Never 500 the user — always produce valid output.

## Example Execution

**Context:** "Meeting discussed Q3 resource allocation: 50% backend, 30% frontend, 20% DevOps."

**Decision:** This is "proportions of a whole" → use `chart(pie)`.

**Output:**

```
{
  "type": "chart",
  "title": "Q3 Resource Allocation",
  "payload": {
    "chart_type": "pie",
    "x_label": "Team",
    "y_label": "percentage",
    "series": [
      {
        "name": "Allocation",
        "points": [
          {"x": "Backend", "y": 50},
          {"x": "Frontend", "y": 30},
          {"x": "DevOps", "y": 20}
        ]
      }
    ]
  },
  "narration": "The team committed 50% of resources to backend infrastructure, 30% to frontend feature work, and 20% to DevOps.",
  "citations": [...]
}
```

---

## Tuning Notes

This file is a living document. After each Agent 1 run, Rahaf logs:

- What decision did Agent 1 make?
- Was it appropriate? If not, what rule should we add/clarify?
- Example: "Agent 1 tried to use `chart(bar)` for a timeline. Added Rule 7 to prioritize `timeline` for sequences."

| Date | Change        | Reason                          |
| ---- | ------------- | ------------------------------- |
| TBD  | Initial rules | Bootstrap rules from plan.md §6 |
