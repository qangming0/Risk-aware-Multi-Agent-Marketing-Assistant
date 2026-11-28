# Taste checker findings

GATE: FAIL 29 (round 1 of 3)

The full gate reused its first rendered result because its source fingerprint does not scan this project’s `ui/` stylesheet or Python source. The supported quick check launched Chrome again against the revised application and returned `GATE: QUICK 23`. These are reported separately; neither is a pass. No waivers were added, and the kit was not edited. The Playwright review is the responsive and interaction evidence for the final app.

## Fresh quick check

```text
gate: checking http://127.0.0.1:8501 (software); this takes a few minutes on a CPU Chrome
gate (quick look at 1440 and 390): 23 FAIL
  FAIL text-only        main#stMain > div.stMainBlockContainer.block-container "Marketing"  [1440, 390]
       the closing section is only text: no picture, icon, mock or effect in it
       fix: give the section a visual: a photograph that fits, the real icons, or a UI fragment on a ground
  FAIL copy-actions     div.st-emotion-cache-137dp3l.e1aouyeq18 > span.stTooltipIcon.st-emotion-cache-19e6i7l > sp  [1440]
       3 actions in the hero ("edit_note Viết nội dung", "checklist Lập kế hoạch", "search Nghiên cứu thị trường"); at most 2
       fix: few actions, one wording: at most 2 in the hero, the main action word for word in nav, hero and close
  FAIL heading-scale    div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440, 390]
       an h2 at 14px, as large as the h1 (13px) or larger (and 2 more like it: "Marketing cho quán cà ph", "Chi tiết lượt xử lý")
       fix: size headings by level: the h1 largest, one size per level, each level below the one above
  FAIL heading-scale    div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440, 390]
       h2 headings in 2 sizes, 14px ("Cuộc trò chuyện") to 36px (x2.57)
       fix: size headings by level: the h1 largest, one size per level, each level below the one above
  FAIL stagger          div.stColumn.st-emotion-cache-168rju8 > div.stVerticalBlock.st-emotion-cache-1p8n0nm > div  [1440]
       3 rows start at 3 different left offsets (+0, +635, +184px)
       fix: start every row of the list on one left edge
  FAIL off-grid         div.stHtml.st-emotion-cache-718ru0 > header.workspace-header > div.workspace-path > span:n  [1440]
       left edge at 381px, 23px off a common edge of its section at 404px (5 elements, like h2)
       fix: move it onto the page margin, or the column edge its section uses
  FAIL text-contrast    div.stMarkdown > div.st-emotion-cache-k2h9z6.ef3bkur2 > div.st-emotion-cache-hb8bi3.e1yqkw  [1440]
       a caption, label or muted line in #a5a19b on #f3f2ef reads 2.3:1 (needs 4.5:1)
       fix: body text in the ink at 7:1 or more; grey (4.5:1 or more) only for captions and labels
  FAIL field-label      div.st-emotion-cache-dy575o.e1w2rk931 > div.st-emotion-cache-1wp6n47.e1w2rk933 > div.st-em  [1440]
       a textarea[type=textarea] without a label you can see: only a placeholder ("Mục tiêu marketing…") names it
       fix: put a <label for> with the field's name above it (references/system.md, Forms); a placeholder is no label
  FAIL focus-ring       [tabindex="-1"]:focus:not(:focus-visible)  [1440]
       "[tabindex="-1"]:focus:not(:focus-visible)" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL focus-ring       .st-emotion-cache-1f7ugbu:focus  [1440]
       ".st-emotion-cache-1f7ugbu:focus" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL focus-ring       .st-emotion-cache-xuv1kb:focus  [1440]
       ".st-emotion-cache-xuv1kb:focus" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL focus-ring       .st-emotion-cache-10f1jtn:focus  [1440]
       ".st-emotion-cache-10f1jtn:focus" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL moment-none      (the page)  [1440]
       a software page (--type) deals no moment: every kind carries one, two on a long page (moments.md)
       fix: deal one (moments.mjs pick --page software) and mount it in its own section
  FAIL hero-screen      main#stMain > div.stMainBlockContainer.block-container "Workspace/MarketingMockChỉ tư vấnC  [1440]
       the hero ends at 968px on a 900px screen, 68px below the fold: it ends at the fold, 1px either way (SR-1)
       fix: make the hero exactly one screen (height: 100svh, its content fitted inside), never taller or shorter
  FAIL one-section      main#stMain > div.stMainBlockContainer.block-container "Workspace/MarketingMockChỉ tư vấnC  [1440]
       a <div> sits directly in <main>: every part of <main> is a <section> (SR-4)
       fix: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one
  FAIL one-heading      div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440]
       the hero holds an h2 (3): its heading is the h1, and an h2 opens the next section (SR-5)
       fix: give each section one h2, first in its .wrap, and the hero only its h1
  FAIL container-edges  main#stMain > div.stMainBlockContainer.block-container "Workspace/MarketingMockChỉ tư vấnC  [1440]
       the content of section 1 runs 304px from the left and 40px from the right (read from its outermost blocks: no .wrap): 304 and 40px are not one margin; the margin is 64-120px at 1440px (one container, equal margins, 2px e
       fix: use one container on every section and the nav (.wrap): one margin left and right, 64-120px on a desktop, 16-24px on a phone
  FAIL container-edges  div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440]
       the h2 starts 768px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)
       fix: start the text on the container's left, or on the one split line every split shares
  FAIL container-edges  div.stVerticalBlock.st-key-conversation > div.stElementContainer.element-container:nth-of-  [1440]
       1 text block starts on a left line at x 488, 184px from the container's left: text starts on the container's left, or on one split line (x 771, 864, 957) (SR-6)
       fix: start the text on the container's left, or on the one split line every split shares
  FAIL container-edges  div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440]
       2 text blocks start on a left line at x 404, 100px from the container's left: text starts on the container's left, or on one split line (x 771, 864, 957) (also "Một yêu cầu. Đội ngũ phân tích, ") (and 2 more like it: "Ma
       fix: start the text on the container's left, or on the one split line every split shares
  FAIL split-pair       div.stMainBlockContainer.block-container > div.stVerticalBlock.st-emotion-cache-1a7fwqm >   [1440]
       the split's columns are off the page's one pair of lines: its right column starts at x 1047, on none of the split lines 771 (k=5), 864 (k=6), 957 (k=7) (SR-8)
       fix: start every split's right column on one shared line (wrap.left + k x (width + 24) / 12, k 5, 6 or 7; 6 on a place page) and end the left one 24px before it
  FAIL copy-actions     div.stElementContainer.element-container:nth-of-type(4) > div.stButton.st-emotion-cache-8a  [390]
       3 actions in the hero ("edit_note Viết nội dung", "checklist Lập kế hoạch", "search Nghiên cứu thị trường"); at most 2
       fix: few actions, one wording: at most 2 in the hero, the main action word for word in nav, hero and close
  FAIL container        page  [1440]
       no .wrap
       fix: put the content in one .wrap
  12 WARN (not blocking), first: copy-headline div.stHtml.st-emotion-cache-718ru0 > hea; copy-headings div.stElementContainer.element-container; copy-buttons div.st-emotion-cache-137dp3l.e1aouyeq18 ; label-centre div.st-emotion-cache-137dp3l.e1aouyeq18 ; copy-length main#stMain > div.stMainBlockContainer.b
GATE: QUICK 23 (not a round; run without --quick to finish)
```

## Full gate (cached first result)

```text
gate: 29 FAIL open (page unchanged since the last run: results reused, not a new round)
  FAIL nav-covers       div.withScreencast > div.stApp.stAppEmbeddingId-tp7nr6wcutt3 > div.stAppViewContainer.appv  [1440]
       sits on top of the text "Chi tiết lượt xử lý" while the page scrolls: part of the line shows beside it
       fix: make the fixed nav one opaque band across the whole screen, or let it scroll away with the page
  FAIL text-only        main#stMain > div.stMainBlockContainer.block-container "Marketing"  [1440, 390]
       the closing section is only text: no picture, icon, mock or effect in it
       fix: give the section a visual: a photograph that fits, the real icons, or a UI fragment on a ground
  FAIL copy-actions     div.st-emotion-cache-137dp3l.e1aouyeq18 > span.stTooltipIcon.st-emotion-cache-19e6i7l > sp  [1440]
       3 actions in the hero ("edit_note Viết nội dung", "checklist Lập kế hoạch", "search Nghiên cứu thị trường"); at most 2
       fix: few actions, one wording: at most 2 in the hero, the main action word for word in nav, hero and close
  FAIL heading-scale    div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440, 390]
       an h2 at 14px, as large as the h1 (13px) or larger (and 2 more like it: "Marketing cho quán cà ph", "Chi tiết lượt xử lý")
       fix: size headings by level: the h1 largest, one size per level, each level below the one above
  FAIL heading-scale    div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440, 390]
       h2 headings in 2 sizes, 14px ("Cuộc trò chuyện") to 36px (x2.57)
       fix: size headings by level: the h1 largest, one size per level, each level below the one above
  FAIL stagger          div.stColumn.st-emotion-cache-168rju8 > div.stVerticalBlock.st-emotion-cache-1p8n0nm > div  [1440]
       3 rows start at 3 different left offsets (+0, +635, +184px)
       fix: start every row of the list on one left edge
  FAIL off-grid         div.stHtml.st-emotion-cache-718ru0 > header.workspace-header > div.workspace-path > span:n  [1440]
       left edge at 381px, 23px off a common edge of its section at 404px (5 elements, like h2)
       fix: move it onto the page margin, or the column edge its section uses
  FAIL text-contrast    div.stMarkdown > div.st-emotion-cache-k2h9z6.ef3bkur2 > div.st-emotion-cache-hb8bi3.e1yqkw  [1440]
       a caption, label or muted line in #7a7875 on #f3f2ef reads 3.93:1 (needs 4.5:1)
       fix: body text in the ink at 7:1 or more; grey (4.5:1 or more) only for captions and labels
  FAIL text-contrast    div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440, 390]
       body text in #716b63 on #fcfbf9 reads 5.1:1 (needs 7:1)
       fix: body text in the ink at 7:1 or more; grey (4.5:1 or more) only for captions and labels
  FAIL text-contrast    div.stSkillsNudge.st-emotion-cache-j94ycq > div.st-emotion-cache-1mwfxck.e1b2nlxp1 > div.s  [1440, 390]
       body text in #686764 on #fcfbf9 reads 5.49:1 (needs 7:1)
       fix: body text in the ink at 7:1 or more; grey (4.5:1 or more) only for captions and labels
  FAIL field-label      div.st-emotion-cache-dy575o.e1w2rk931 > div.st-emotion-cache-1wp6n47.e1w2rk933 > div.st-em  [1440]
       a textarea[type=textarea] without a label you can see: only a placeholder ("Mô tả mục tiêu marketing của b") names it
       fix: put a <label for> with the field's name above it (references/system.md, Forms); a placeholder is no label
  FAIL focus-ring       [tabindex="-1"]:focus:not(:focus-visible)  [1440]
       "[tabindex="-1"]:focus:not(:focus-visible)" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL focus-ring       .st-emotion-cache-1f7ugbu:focus  [1440]
       ".st-emotion-cache-1f7ugbu:focus" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL focus-ring       .st-emotion-cache-1hldxbs:focus  [1440]
       ".st-emotion-cache-1hldxbs:focus" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL focus-ring       .st-emotion-cache-1b1yxvi:focus  [1440]
       ".st-emotion-cache-1b1yxvi:focus" in the page removes the focus outline and sets nothing in its place
       fix: keep the kit's :focus-visible ring, or put a change of the same strength (a 2px line in --action) in the rule that removes it
  FAIL moment-none      (the page)  [1440]
       a software page (--type) deals no moment: every kind carries one, two on a long page (moments.md)
       fix: deal one (moments.mjs pick --page software) and mount it in its own section
  FAIL hero-screen      main#stMain > div.stMainBlockContainer.block-container "Workspace/MarketingMockChỉ tư vấnC  [1440]
       the hero ends at 968px on a 900px screen, 68px below the fold: it ends at the fold, 1px either way (SR-1)
       fix: make the hero exactly one screen (height: 100svh, its content fitted inside), never taller or shorter
  FAIL one-section      main#stMain > div.stMainBlockContainer.block-container "Workspace/MarketingMockChỉ tư vấnC  [1440]
       a <div> sits directly in <main>: every part of <main> is a <section> (SR-4)
       fix: put every block of <main> in a <section>, and give a band its own section instead of a ground inside one
  FAIL one-heading      div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440]
       the hero holds an h2 (3): its heading is the h1, and an h2 opens the next section (SR-5)
       fix: give each section one h2, first in its .wrap, and the hero only its h1
  FAIL container-edges  main#stMain > div.stMainBlockContainer.block-container "Workspace/MarketingMockChỉ tư vấnC  [1440]
       the content of section 1 runs 304px from the left and 40px from the right (read from its outermost blocks: no .wrap): 304 and 40px are not one margin; the margin is 64-120px at 1440px (one container, equal margins, 2px e
       fix: use one container on every section and the nav (.wrap): one margin left and right, 64-120px on a desktop, 16-24px on a phone
  FAIL container-edges  div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440]
       the h2 starts 768px right of the container's left: every h1 and h2 starts on it, 2px either way (SR-6)
       fix: start the text on the container's left, or on the one split line every split shares
  FAIL container-edges  div.stVerticalBlock.st-key-conversation > div.stElementContainer.element-container:nth-of-  [1440]
       1 text block starts on a left line at x 488, 184px from the container's left: text starts on the container's left, or on one split line (x 771, 864, 957) (SR-6)
       fix: start the text on the container's left, or on the one split line every split shares
  FAIL container-edges  div.stElementContainer.element-container:nth-of-type(1) > div.stHtml.st-emotion-cache-718r  [1440]
       2 text blocks start on a left line at x 404, 100px from the container's left: text starts on the container's left, or on one split line (x 771, 864, 957) (also "Một yêu cầu. Đội ngũ phân tích, ") (and 2 more like it: "Ma
       fix: start the text on the container's left, or on the one split line every split shares
  FAIL split-pair       div.stMainBlockContainer.block-container > div.stVerticalBlock.st-emotion-cache-1a7fwqm >   [1440]
       the split's columns are off the page's one pair of lines: its right column starts at x 1047, on none of the split lines 771 (k=5), 864 (k=6), 957 (k=7) (SR-8)
       fix: start every split's right column on one shared line (wrap.left + k x (width + 24) / 12, k 5, 6 or 7; 6 on a place page) and end the left one 24px before it
  FAIL nav-covers       div.withScreencast > div.stApp.stAppEmbeddingId-tp7nrr7ftrnl > div.stAppViewContainer.appv  [390]
       sits on top of the text "Workspace" while the page scrolls: part of the line shows beside it
       fix: make the fixed nav one opaque band across the whole screen, or let it scroll away with the page
  FAIL collide          div.withScreencast > div.stApp.stAppEmbeddingId-tp7nrr7ftrnl > div.stAppViewContainer.appv  [390]
       at the top of the page the fixed bar covers "Workspace": nothing scrolls it out from under the bar
       fix: on a phone nothing lies on anything else: let the section grow with its content (min-height for its screens, never a fixed height; --hm: 2 when it needs two) or cut what it holds; keep pictures and cards off the buttons;
  FAIL copy-actions     div.stElementContainer.element-container:nth-of-type(4) > div.stButton.st-emotion-cache-8a  [390]
       3 actions in the hero ("edit_note Viết nội dung", "checklist Lập kế hoạch", "search Nghiên cứu thị trường"); at most 2
       fix: few actions, one wording: at most 2 in the hero, the main action word for word in nav, hero and close
  FAIL collide          div.withScreencast > div.stApp.stAppEmbeddingId-tp7nscibdk9u > div.stAppViewContainer.appv  [320]
       at the top of the page the fixed bar covers "Workspace": nothing scrolls it out from under the bar
       fix: on a phone nothing lies on anything else: let the section grow with its content (min-height for its screens, never a fixed height; --hm: 2 when it needs two) or cut what it holds; keep pictures and cards off the buttons;
  FAIL container        page  [1440, 390]
       no .wrap
       fix: put the content in one .wrap
  19 WARN (not blocking), first: copy-headline div.stHtml.st-emotion-cache-718ru0 > hea; copy-headings div.stElementContainer.element-container; copy-buttons div.st-emotion-cache-137dp3l.e1aouyeq18 ; nav-family div.withScreencast > div.stApp.stAppEmbe; copy-length main#stMain > div.stMainBlockContainer.b
A FAIL you judge false: add {"check": "<id>", "target": "<its where, enough to name that one finding>", "reason": "<why, 12+ characters>"} to .taste-skill/waivers.json (one finding each, 5 at most, never for kit-edited or checker-gaming); it goes in your report. Never edit the kit's files or hide the page from the checker.
GATE: FAIL 29 (round 1 of 3)
```
