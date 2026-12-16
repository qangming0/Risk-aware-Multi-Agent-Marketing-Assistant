# Bàn giao mã nguồn cho nhóm CS311

Historical handover snapshot. Current product/setup and evidence hierarchy: [current index](final-integration/README.md). Preserve this dated source record;it is not the consolidated launch guide.


Ngày chốt: **11/12/2026 (Asia/Ho_Chi_Minh)**. Repository: [Risk-aware Multi-Agent Marketing Assistant](https://github.com/qangming0/Risk-aware-Multi-Agent-Marketing-Assistant), nhánh `feature/coordinator-agent`; không merge `main`, không tạo release/tag mới.

## Snapshot và phạm vi bàn giao

Implementation hiện hữu được checkpoint tại `1196515d5a5bdcde1ef61fc134ed48cc546ba16a`; bổ sung 30 frozen historical assets bắt buộc cho offline validator tại **`91569f806eae1d9dc60740c32632d8bd8a3cf73c`**. Commit `fcac62cb194d65fac05a92ae899dffac410554cc` bổ sung đầy đủ transitive test dependencies: 171 frozen offline results và một original public-output unit được test đọc trực tiếp. Commit **`431e525159e81fa58028674c3c359eeb856232f9`** bổ sung sáu public-output journals được fixtures tham chiếu. Đây là baseline source/packaging cuối dùng cho chương kiến trúc; application logic không đổi. Commit tài liệu bàn giao tiếp theo chỉ thêm tài liệu và bản trích bằng chứng. Để lấy cùng một baseline đầy đủ cả chương kiến trúc, hai thành viên dùng SHA của commit `docs: add academic system architecture chapter and diagrams` trên nhánh này, được xác nhận trong kết quả bàn giao.

Version trong source vẫn **0.4.1**; functionality v0.5.0 là **development snapshot chưa release**, không cam kết stable hoặc production-ready. Bản kiểm tra đầu phiên vẫn có 14 tracked modifications, 944 untracked files, staging rỗng; HEAD local và remote cùng `96b369bf6a7f80a0e59a0c5cde9b718b16b93be8`, khớp audit 10/12. Source mới nay được checkpoint, thay vì chỉ báo cáo audit như checkpoint trước.

Có năm logical Agents, typed reports, Research planning/synthesis, Strategy alternatives, Risk & Cost review, Creative draft, bounded support/revision, Groq/OpenAI integration, CLI/UI và hạ tầng evaluation. Agents chạy tuần tự trong cùng process; Decision Model là Python orchestration, không phải Agent thứ sáu. Không phải mọi yêu cầu đều gọi cả năm Agents.

## Cấu trúc và tài nguyên cần giữ

| Đường dẫn | Vai trò |
|---|---|
| `marketing_team/engine.py`, `models.py`, `agents.py` | Engine, Shared State/contracts, Coordinator và role instructions |
| `marketing_team/{research,strategy,review,creative,specialists,decisions}.py` | Specialist flows, validation và role-decision adapters |
| `marketing_team/{providers,policy,runtime,resources}.py` | Provider/tool adapters, chính sách và resource accounting |
| `marketing_team/prompts/` | Legacy prompts và candidate/decision prompts; giữ nguyên |
| `cli.py`, `app.py`, `ui/`, `.streamlit/config.toml` | CLI, Streamlit, trình bày và cấu hình UI |
| `tests/`, `tests/fixtures/` | Unit/regression/integration, synthetic và recorded public fixtures |
| `evaluation/{research,agents,system,live}/` | Research/specialist/system evaluation; baselines, ablations, quota, resume, review tools |
| `evaluation/dataset.vi.json`, `evaluation/prompts/`, `evaluation/manifest.json` | Frozen Coordinator assets |
| `scripts/` | Offline network guard, matrix và validation utilities |
| `docs/development/v0.5.0-baseline-integrity.json` | Hashes protected assets; cần cả historical results được tham chiếu |
| `docs/releases/`, `docs/development/`, `docs/PROJECT_STATUS_REPORT.md` | Tài liệu lịch sử; đọc theo ngày, không coi mọi readiness statement là hiện trạng |
| `docs/handover/` | Inventory, kết quả verification và curated evidence |

## Môi trường và cài đặt

README yêu cầu Python 3.10+; phiên bàn giao dùng Linux/POSIX và Python 3.14.7. Live quota locking dùng `fcntl`; khả năng portability trên Windows chưa được xác nhận. Dependencies chính: Pydantic `>=2.7,<3`, Pillow `>=10,<13`; dev: pytest `>=8,<10`; UI: Streamlit `>=1.49,<2`. Không có Python lockfile. Node/Playwright chỉ phục vụ UI capture, không bắt buộc chạy engine/CLI.

```bash
git clone https://github.com/qangming0/Risk-aware-Multi-Agent-Marketing-Assistant.git
cd Risk-aware-Multi-Agent-Marketing-Assistant
git switch feature/coordinator-agent
# Kiểm tra SHA bàn giao trước khi tạo nhánh công việc.
git rev-parse HEAD
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt -r requirements-ui.txt
```

Đây là hướng dẫn cài đặt từ khai báo trong repository; phiên này dùng virtualenv sẵn có, không kiểm fresh install hoặc kiểm availability package/model trên Internet. API không cần cho Mock. `.env.example` chỉ là template; chương trình **không tự load `.env`**. Các biến dùng trong source: `LLM_PROVIDER`, `OPENAI_API_KEY`, `GROQ_API_KEY`, `TAVILY_API_KEY`, `OPENAI_MODEL`, `GROQ_MODEL`, `OPENAI_IMAGE_MODEL`, `OPENAI_SCHEMA_ENFORCEMENT`. Đặt credentials trong shell khi có phiên live được cấp phép; không commit giá trị thật.

## Chạy Mock và offline verification

```bash
.venv/bin/python scripts/offline_validate.py module cli 'Viết caption giới thiệu cà phê' --json
.venv/bin/python scripts/offline_validate.py module cli 'Nghiên cứu thị trường và lập kế hoạch ngân sách 5 triệu' --json
# UI tương tác: giữ chế độ Mock mặc định.
.venv/bin/python -m streamlit run app.py
# Output phải là thư mục mới; thay hậu tố nếu đã tồn tại.
.venv/bin/python scripts/run_offline_matrix.py --output /tmp/cs311-team-validation-new
# Hoặc chỉ kiểm thử:
.venv/bin/python scripts/offline_validate.py pytest -q
```

Phiên bàn giao chạy **một full offline matrix** tại `/tmp/cs311-handover-validation-20261211`: **704 passed, 0 failed, 0 skipped (13.55 giây); 22/22 jobs exit 0; 0 external network attempts**. Protected assets được kiểm trước/sau mỗi job. Kết quả máy đọc được: `docs/handover/OFFLINE_VERIFICATION.json`. Đây là kết quả ngày 11/12; kết quả 704 của ngày 10/12 trong audit là snapshot lịch sử riêng.

Clean checkout bằng `git archive` ban đầu phát hiện thiếu 30 historical results được integrity manifest tham chiếu. Các file này được đóng gói nguyên byte tại commit `91569f8`; sau đó clean checkout `/tmp/cs311-handover-clean-packaged` chạy thành công Mock CLI Research + kế hoạch ngân sách qua network guard, protected assets verified, network attempts 0. Kiểm các dependency gián tiếp phát hiện thêm 171 frozen offline results và một historical public-output unit cần cho tests. Lần kiểm suite từ archive có 664 passed/40 failed: thiếu public-output journals và không có Git metadata cho identity checks. Đây là lỗi đóng gói/phương thức checkout, không phải thay đổi hành vi application. Sau khi thêm sáu journals nguyên byte và dùng clean Git clone `/tmp/cs311-handover-clean-git`, suite đạt **704 passed, 0 failed, 0 skipped (14.01 giây), 0 network attempts**, protected assets verified. Không chạy lại full evaluation matrix và không sửa application/prompt/dataset. Clean check dùng virtualenv sẵn có ngoài checkout; không chứng minh fresh dependency install. Source/imports cần cho mock execution đã được kiểm qua execution này; UI có tests trong matrix nhưng không mở browser mới.

`git diff --check` trong matrix exit 0. Khi stage các file trước đây untracked, Git báo blank line cuối `tests/test_shared_schema_audit.py` và CRLF ở các frozen CSV. Giữ nguyên các byte lịch sử và hashes, không sửa test/results để làm sạch formatting.

## Evaluation và hướng dẫn live chỉ để tham khảo

Research, Strategy, Risk & Cost, Creative có scripted suites. `evaluation/system` cung cấp single/static/agentic, matched/natural protocols và ablations `research_refinement`, `cross_agent_feedback`, `dynamic_support`. Các runner offline dùng authored fixtures, không đo intelligence hoặc semantic quality. Các expected labels không phải input production. Không chỉnh dataset, baseline hoặc scoring để thay kết quả.

Live runner nằm ở `evaluation/live/`; đọc README và proposed budget tương ứng. Ví dụ tham khảo **không thực hiện trong bàn giao**:

```bash
.venv/bin/python -m evaluation.live --suite system --provider groq --model openai/gpt-oss-120b --interface-version role-decision-v1 --groq-compatibility shared-best-effort --configuration agentic --protocol matched --split dev --case SYS02 --limit 1 --per-case-requests 6 --per-case-logical-calls 5 --budget evaluation/live/proposed-role-decision-v1-sys02-budget.json --dry-run --output /tmp/cs311-live-reference-new
```

`--dry-run` không phải live result hoặc approval. Thực thi thật ở phiên được phép cần credentials, budget đầy đủ, `--authorize-live`, `--authorization-id`, `--approval-budget-sha256` đúng normalized hash, output mới và ledger bền vững. Không reset ledger để vượt quota. Source/input/prompt/budget identities thay đổi có thể làm resume không hợp lệ. CLI/UI live thông thường là đường chạy khác experiment runner. Default interface vẫn `legacy`; `role-decision-v1` là opt-in. Groq không hỗ trợ image generation; không fallback sang OpenAI.

## Bằng chứng lịch sử và giới hạn hiện tại

Curated package: `docs/handover/evidence/`, có `manifest.json`, bản trích 20 historical live summaries/units, validation errors, schema metadata, execution events không chứa detail reasoning và đại diện offline metrics. Mỗi bản trích ghi path/hash bản gốc và classification; không thay đổi originals. Curated derivatives không chép raw request payload, provider reasoning stream, authorization label, private reviewer mapping hoặc SQLite ledger. Ngoại lệ packaging có chủ đích: sáu sanitized public-output journals và một original unit tại `artifacts/live-system-sys02-02/units/f8aaff27cd3f97b8bf7c37c8.attempt-0001.json` được commit nguyên byte vì regression test đọc trực tiếp. Đã kiểm các dependency này chỉ chứa input case tổng hợp, public outputs/validation và opaque request/experiment IDs, usage và timestamp công khai của ca tổng hợp; không chứa credentials, private reasoning hoặc ledger. Đây là historical failed execution, không phải success. Public final outputs/typed reports chỉ là artifact lịch sử, không được xác thực độc lập với vendor.

- `phase7e-repair-sys02-live-01`: task COMPLETE cho caption; Coordinator → Creative, một repair, synthesis fallback do local quota. Không có Research/Strategy/Risk, support/revision hoặc search/image thật.
- `phase7e-repair-sys09-20261210-live-01`: PARTIAL; Coordinator semantic validation lỗi `boxes[7]` sau initial + repair; chưa delegation.
- `live-research-03`: report PARTIAL; LLM live nhưng search dùng local evidence. `live-strategy-03`: NEED_SUPPORT. `live-risk-cost-02`: NEED_REVISION. `live-creative-03`: isolated COMPLETED. Hoàn thành experiment unit không đồng nghĩa hoàn thành workflow người dùng.
- Research01/02 và Strategy01 lưu schema failures; SYS02 cũ lưu input/token bound failures; SYS09 cũ có zero-transport local quota stop. Role-decision offline evidence là fixtures, không phải LLM outcomes.
- `evaluation/results/research-v050-*` là offline fixtures; `groq-*` và `v041-dev-live-*` là historical live pilots, gồm failure. Dry-run entries trong manifest chỉ ghi path/hash, không khẳng định đã gọi model.

Originals nằm trong `artifacts/` và `evaluation/results/`. Bản sao local riêng **`/tmp/cs311-private-handover-20261211/`** chứa originals và `MANIFEST.json` SHA256; package PRIVATE, không public nguyên gói. `/tmp` không bền vững: người nhận cần chuyển sang nơi lưu nội bộ được kiểm soát nếu cần lưu dài hạn. Repo GitHub đã có curated package và frozen validator inputs nên chạy offline không phụ thuộc package private.

Citation IDs/URL hợp lệ không chứng minh entailment, độ mới hoặc uy tín nguồn. Research đọc snippets giới hạn. Creative chỉ kiểm claims tự khai báo; prose có thể chứa business facts bịa khi `claims=[]`. Cùng model nhiều role có thể sai tương quan. Structured output/context/quota failures còn tồn tại; full five-agent live collaboration, live market search/image, human semantic ratings và comparative superiority chưa được xác minh. Ngân sách chiến dịch khác API expenditure; API cost telemetry chưa có giá trị xác thực. Persistence chat chỉ session memory, không durable task resume.

## Inventory, an toàn và bảo toàn

`docs/handover/FILE_INVENTORY.json` phân loại toàn bộ 14 modified + 944 untracked ban đầu: A application, B testing/evaluation, C docs, B_FROZEN_VALIDATOR_DEPENDENCY và các file giữ local. Existing implementation có 135 file checkpoint (A:31, B:77, C:27); thêm 30 frozen validator assets, 171 transitive frozen test assets và bảy original public-output test dependencies (một unit, sáu journals). Các thư mục đã tracked như requirements, frozen Coordinator prompts/dataset, UI CSS không cần commit lại.

Không đưa lên Git: 618 generated result files còn lại và bốn command-log/working-tree snapshot docs dư thừa; 322 artifacts tiếp tục bị ignore gồm logs, ledgers, private mapping, ảnh Mock, dry-runs và live originals; dependencies `.venv/`, `node_modules/` và caches giữ local. Inventory ghi từng untracked original và từng ignored artifact, nhóm/count cho dependency/cache. Không xóa file local. `.gitignore` hiện tại đã loại `.env*` (trừ template), secrets Streamlit, artifacts, logs, outputs và installed dependencies nên không cần đổi.

Pattern scan intended files và curated outputs không phát hiện real credential; các hits trong tests là synthetic secrets/URL fixtures đã đối chiếu ngữ cảnh. Không in secret literal. Đây là scan có giới hạn, không chứng nhận DLP/Git-history toàn diện. Template key values rỗng. Baseline assets, prompts và mọi application source được đối chiếu SHA256 trước/sau, không thay byte trong phiên. Những diff implementation so với checkpoint cũ là công việc có sẵn, không phải feature được phát triển trong bàn giao.

## Bắt đầu công việc độc lập

Member 2 và Member 3 lấy **cùng SHA bàn giao đã xác nhận**, rồi tự tạo nhánh; không tự động tạo trong phiên này:

```bash
# Sau khi fetch và checkout SHA bàn giao đã xác nhận:
git switch -c feature/agent-live-completion       # Member 2
# Ở checkout riêng từ đúng cùng SHA:
git switch -c feature/evaluation-and-report      # Member 3
```

Member 2 tiếp tục engineering/live-completion trong phạm vi phân công. Member 3 tiếp tục evaluation/human review và tích hợp báo cáo. Hai thành viên cập nhật phần kiến trúc bị tác động bởi thay đổi tương lai và bảo toàn identities của evidence cũ. A03 của Member 1 là `PENDING_EXTERNAL_DEPENDENCY`: chưa có near-final academic PDF; checklist nằm ở `docs/report/FINAL_REVIEW_CHECKLIST.md`. Không có đánh giá PDF được thực hiện hoặc PDF thay thế được tạo trong phiên này.
