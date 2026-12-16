# Final human acceptance proposal

**Bugfix closure supersession:** the Mock zero-budget failure below is preserved historical evidence at0ba602f. It is now corrected and verified by48targeted tests,984tests+4subtests/22jobs and realbrowser5M→2M→0 withnewreviewIDs. DIRECTprovisionalstatusisnowPARTIAL,notFAILED;truefailuresremainFAILED. No critical engineering blocker remains in the verified scope. Rawarchives,humanre-evaluation and OFFICE_RENDERING_PENDING remain;humanacceptance/mainmerge not executed. See BUGFIX_RELEASE_CLOSURE.md for exact tested identity and remaining limits.


## Decision proposed

Accept the completed documentation/evidence-analysis package for conservative academic review and presentation preparation. Do **not** declare unconditional product acceptance or merge main yet. No human approval is presumed.

| Area | Actual readiness |
|---|---|
| Engineering | Accepted971tests+4/22jobs reused;runtime/tests unchanged. Real browser uncovered zero-budget Mock history failure;correction decision pending. |
| Demonstration | Caption,5Mplan,2Mfollowup,trace/PNG round-trip verified through realChromeMock. Disclose zero-budget failure;clarification and DIRECT unknown-cost remain stub-only for those exact paths. |
| Report |44-pagePDF built,all pages rendered/visually inspected by assistant;technical checks pass. Human/instructor acceptance pending. |
| Presentation |16-slideeditablePPTX plus source-layoutPDF preview and speaking script. Actual Office render unverified because Impress absent;must open/review/export in Office before submission. |
| Research evidence |C totals and categories verified;source9061450distinct from final. Raw archiveNOT_AVAILABLE,transfermanifest prepared. No superiority claim. |
| Human evaluation |Original391/393maximum scores preserved;response-only form/calibration/adjudication instructions prepared;genuine re-evaluationHUMAN_REQUIRED. |
| Submission |Checksum-manifestZIP prepared as a review package,not certification against unknown university rules. |

## Human actions before final acceptance

1. Decide the smallest authorized correction/review for Mock budget0 after5M→2M;no runtime fix has been attempted here.
2. Open editablePPTX in PowerPoint/Impress,inspect all16slides,export official preview and rehearse.
3. Review final academicPDF,team metadata,references and course-specific submission rules.
4. Transfer C's sanitized original Supervisor/Gemini archives and private human sheets through a suitable private channel;verify supplied checksums without rerunning experiments.
5. If semantic quality ranking is required,have actual independent humans calibrate and re-evaluate,retain original scores and record adjudication separately.

## Is another live experiment necessary?

Not necessary solely to prepare a conservative report of the evidence already collected. Currentdata does not establish final-source live quality,Agentic superiority or realweb freshness. Stronger causal/qualityclaims would require a user-approved methodology,source/protocol/budget and trustworthy review. No live call is proposed as an automatic action,and historicalPhase6Cremains stopped.

## Proposed main procedure — not executed

After explicit acceptance and a decision on the defect:fetch currentmain/featuretips;review the exact candidate and concurrentchanges;use a reviewed normalmerge/PR following team policy;retain source-specific experimentrecords and negativeoutputs;verify mainSHA afterward. Do notforcepush,rewrite memberbranches,createa release or tag under this proposal. Additionalliveactivity requires separateexactauthorization.

Illustrative exact Git procedure **only after approval**, using the human-approved final SHA from FINAL_COMPLETION_STATE.json (replace the placeholder; never silently use a moving tip):

```bash
git fetch origin
APPROVED_CANDIDATE_SHA='<human-approved-final-SHA>'
git worktree add -b acceptance/main-review ../cs311-main-review origin/main
git -C ../cs311-main-review merge --no-ff --no-commit "$APPROVED_CANDIDATE_SHA"
git -C ../cs311-main-review diff --cached --stat
# Human review of the merge and any branch-protection/PR requirements occurs here.
# Only if the team's policy explicitly permits a direct approved normal merge:
git -C ../cs311-main-review commit -m 'Merge accepted CS311 final candidate'
git -C ../cs311-main-review push origin HEAD:main
git ls-remote origin refs/heads/main
```

If protected-main policy requires a PR, push the review branch and use that review process instead of the direct-main push. Stop on concurrent divergence or a substantive conflict; no force-push. None of these proposed main commands were executed.
