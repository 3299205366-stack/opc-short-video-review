# Data Review Playbook

Use this playbook after a video has been published. Diagnose the funnel before rewriting the script.

## Metric Normalization

Prefer account-specific baselines. If no baseline exists, compare videos from the same platform, niche, duration range, and format. Treat generic thresholds as weak signals.

Core formulas:

- **Click/open rate** = starts or views / impressions, when impressions are available
- **Average watch percent** = average watch time / video duration
- **Engagement rate** = (likes + comments + shares + saves) / views
- **Like rate** = likes / views
- **Comment rate** = comments / views
- **Share rate** = shares / views
- **Save rate** = saves / views
- **Follow rate** = follows / views
- **Profile click rate** = profile clicks / views
- **Click or conversion rate** = clicks or conversions / views, unless the platform reports a better denominator

## Funnel Diagnosis

| Bottleneck | Signals | Likely Script Cause | Next Fix |
| --- | --- | --- | --- |
| Low impressions | Low distribution across all engagement/retention | Topic/account/platform fit may be weak; sample too small | Test sharper topic packaging and compare to account baseline |
| Low click/open rate | Good impressions but low starts or cover/title CTR | Cover/title/hook promise is vague or mismatched | Rewrite cover/title as a concrete outcome, mistake, or conflict |
| Early retention drop | Weak 2s/3s/5s retention | Slow setup, unclear viewer benefit, creator intro, weak first sentence, or cover/title mismatch | Start with payoff, contradiction, or problem in viewer language |
| Mid-video drop | Good early retention but poor average watch or curve dip | Too much explanation, no escalation, delayed proof | Add examples, progress markers, pattern breaks, and earlier payoff |
| Low completion | Viewers understand but do not need the ending | Payoff predictable, no open loop, video too long | Shorten, move key reveal later, create a stronger payoff bridge |
| Low likes | Viewers consume but do not feel identity or appreciation | Useful but emotionally flat | Add sharper stance, relatable detail, or "that is me" moment |
| Low comments | Little disagreement or personal response | No question, no tension, no binary choice | Ask for a decision, tradeoff, confession, or audience example |
| Low shares/saves | Not useful enough to revisit or send | Weak checklist, low novelty, no social utility | Add template, checklist, surprising framing, or "send this to..." reason |
| Low follows | Video works alone but not as an account promise | Missing series, expertise lane, or next expectation | Add recurring format, stronger author POV, and follow reason |
| Low conversion | Attention does not transfer to action | CTA mismatch, insufficient proof, offer not integrated | Tie CTA to pain solved in video; add proof and lower-friction next step |

## Interpreting Patterns

- **High retention + low engagement**: Content is clear but not emotionally or socially charged. Add stance, identity, or save/share utility.
- **High engagement + low conversion**: The audience reacted, but the offer or next step did not fit the moment. Rebuild CTA around the video's promise.
- **High views + low follows**: The topic traveled, but the account promise was not memorable. Create a repeatable series or stronger expert identity.
- **Low early retention + strong comments from the few who stay**: The insight may be good but the opening is filtering too hard. Keep the body, rebuild the first 5 seconds.
- **One outlier beats the rest**: Extract hook pattern, topic category, audience state, format, and traffic source before assuming the exact wording is the cause.
- **Good script metrics + low distribution**: Do not rewrite the script blindly. Check topic ceiling, account label, traffic source, publish time, and platform competition.
- **Good completion + low save/share on Xiaohongshu/Bilibili**: Viewers may finish but not find reusable value. Add checklist, template, comparison, or sourceable proof.

## CSV Analysis Script

If the user provides a CSV export, run:

```bash
python3 scripts/analyze_metrics.py path/to/export.csv
```

The helper detects common Chinese/English column names, attempts UTF-8/GBK decoding, converts counts into rates, reports batch medians, and lists initial signals. Use `--json` when another tool needs structured output:

```bash
python3 scripts/analyze_metrics.py path/to/export.csv --json
```

Read the script output as a starting point. It is allowed to override its signals when platform context, screenshots, or account history show better evidence.

## Output Template

```markdown
**Verdict**
The main bottleneck is ... Evidence: ...

**Data Quality**
Present: ...
Missing/uncertain: ...

**Funnel**
- Exposure/click:
- Early retention:
- Mid retention:
- Completion:
- Engagement:
- Follow/conversion:

**Diagnosis**
The script likely lost/gained viewers because ...
Script causes:
Non-script causes:

**Next 3 Tests**
1. Change ... Measure ...
2. Change ... Measure ...
3. Change ... Measure ...

**Experience To Keep**
- Pattern:
- Evidence:
- Confidence:
- Next test:
```
