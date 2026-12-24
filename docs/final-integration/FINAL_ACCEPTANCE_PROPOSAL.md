# Final human acceptance proposal

> **Cập nhật 23/12/2026, tối: ứng viên nghiệm thu là đầu nhánh `feature/final-integration` = `522a513` (cây code giống `684f011`) cộng bản cập nhật tài liệu của Phiên 2b.** Gate offline: 292 test mục tiêu đạt; toàn bộ 1212 tests + 4 subtests đạt; ma trận 22/22 jobs đạt; 0 truy cập mạng ngoài; tài sản được bảo vệ khớp hash; Python 3.14.7. Mô hình demo `openai/gpt-oss-120b` (Groq). Demo theo thứ tự Live, bản ghi các lượt chạy AI thật, rồi Mock (chỉ là chế độ kiểm thử offline). Bốn câu trả lời thật được chọn ở [evidence-final/live-queries/](evidence-final/live-queries/README.md) là ví dụ minh họa, không phải số liệu thực nghiệm. Bản vá lần 10 đã hoàn tác; lỗi live còn mở ở [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Bản demo khác các runtime đã đo ở Chương 6 (`9061450`, `4e9be3b`). Merge vào main chỉ sau khi nhóm đồng ý (`git merge --ff-only`), không force-push, không tag nếu Minh chưa yêu cầu. Khối bên dưới là trạng thái trước đó.

> **Cập nhật 23/12/2026: ứng viên nghiệm thu là `feature/final-integration` sau khi merge `docs/human-reeval-agreement` và bản demo CaféCrew `303e64a`** (cây mã giống `19d5275`). Gate offline: 258 test mục tiêu đạt; toàn bộ 1178 tests + 4 subtests đạt; ma trận 22/22 jobs đạt; 0 truy cập mạng ngoài; tài sản được bảo vệ khớp hash; Python 3.14.7. Bản demo khác các runtime đã đo ở Chương 6 (`9061450`, `4e9be3b`); quan sát live 23/12 nằm ở [evidence-final/live-cafecrew-20261223/](evidence-final/live-cafecrew-20261223/README.md) và không phải kết quả thực nghiệm. Slide bảo vệ là `slides-beamer/main.pdf` (PPTX đã bị thay thế). Merge vào main chỉ sau khi nhóm đồng ý: dùng `git merge --ff-only origin/feature/final-integration` khi main là tổ tiên, không force-push, không tag nếu Minh chưa yêu cầu. Các mục bên dưới là lịch sử.

> Trạng thái mới hơn (finalization 17/12/2026, runtime `4e9be3b`): 1014 tests + 4 subtests, 22/22 matrix jobs, 0 external network, 0 live API call; deck đã render bằng LibreOffice Impress 24.2.7, PowerPoint chưa kiểm; report PDF 48 trang. Xem [MASTER_TASK_TRACKER.md](MASTER_TASK_TRACKER.md) và [KNOWN_ISSUES.md](KNOWN_ISSUES.md). Banner bugfix bên dưới là lịch sử; bảng readiness đã cập nhật 18/12/2026.

**Bugfix closure supersession:** the Mock zero-budget failure below is preserved historical evidence at0ba602f. It is now corrected and verified by48targeted tests,984tests+4subtests/22jobs and realbrowser5M→2M→0 withnewreviewIDs. DIRECTprovisionalstatusisnowPARTIAL,notFAILED;truefailuresremainFAILED. No critical engineering blocker remains in the verified scope. Rawarchives,humanre-evaluation and OFFICE_RENDERING_PENDING remain;humanacceptance/mainmerge not executed. See BUGFIX_RELEASE_CLOSURE.md for exact tested identity and remaining limits.


## Decision proposed

Accept the completed documentation/evidence-analysis package for conservative academic review and presentation preparation. Do **not** declare unconditional product acceptance or merge main yet. No human approval is presumed.

| Area | Actual readiness |
|---|---|
| Engineering | Gate hiện hành tại runtime `522a513`: 1212 tests + 4 subtests, 22/22 jobs, 0 external network (trước đó: 1014 tại `4e9be3b`, 971 tại `7d4d2b3`, 984 tại bugfix closure). Lỗi Mock ngân sách 0 đồng mà browser phát hiện đã được sửa và xác minh ở bugfix closure (`0ba602f`, xem BUGFIX_RELEASE_CLOSURE.md); không còn chờ quyết định. |
| Demonstration | Caption,5Mplan,2Mfollowup,trace/PNG round-trip verified through realChromeMock. Disclose zero-budget failure;clarification and DIRECT unknown-cost remain stub-only for those exact paths. |
| Report | PDF 48 trang (số trang và hash: `output/pdf/build-validation.json`), mọi trang đã render và assistant kiểm bằng mắt; technical checks pass. Human/instructor acceptance pending. |
| Presentation | PPTX 16 slide chỉnh sửa được, kèm PDF source-layout preview và speaking script. Đã render bằng LibreOffice Impress 24.2.7 (16/16 slide, không vỡ layout); PowerPoint chưa kiểm, nếu trình chiếu bằng PowerPoint thì mở thử trước. |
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
