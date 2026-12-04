# Report C-M1 — DuongQuangBao-2A202603362

Frozen at `2026-12-04T12:48:36+07:00` · benchmark `tau2-bench-retail` @ `7c1e4b9a2f05` · harness `dac13471cfe4` (git, dirty=False)

## 0. Pre-flight
- Benchmark pin verified: **True** (tree `f41886b8be0205b2…`)
- Harness matches instructor release `3f9d2c61b8a0`: **True**
- Dependencies match requirements.lock: **True** (Python 3.12.1)
- Slice checksums: retail_dev_task_ids.json=True, bfcl_fallback_task_ids.json=True, reference_score.json=True
- Pilot (3 tasks, n=1, cap $2): problems = none
- Fallback to BFCL multi-turn: **False** — Longest simulator failure streak was 12.0 min (<= 15.0 min) and spend $0.00 <= $15.00.

## 1. Audit of the 60-trajectory calibration slice (Gate 1)
| audit_label | count | share |
|---|---|---|
| Valid | 38 | 0.6333 |
| Ambiguous-Instruction | 6 | 0.1 |
| Checker-Bug | 7 | 0.1167 |
| Simulator-Drift | 5 | 0.0833 |
| Env-Flake | 4 | 0.0667 |

Double audit (6 trajectories = 10 %): Cohen's κ = **0.3571**

| trajectory_id | primary_label | peer_label | final_label | rule |
|---|---|---|---|---|
| traj_010 | Valid | Ambiguous-Instruction | Ambiguous-Instruction | ambiguity-wins |
| traj_024 | Simulator-Drift | Simulator-Drift | Simulator-Drift | agree |
| traj_029 | Env-Flake | Simulator-Drift | Env-Flake | evidence-wins |
| traj_035 | Valid | Valid | Valid | agree |
| traj_040 | Ambiguous-Instruction | Ambiguous-Instruction | Ambiguous-Instruction | agree |
| traj_058 | Checker-Bug | Valid | Checker-Bug | evidence-wins |

Exclusion log (task level):

| id | reason | trajectories |
|---|---|---|
| retail_000 | Ambiguous-Instruction | traj_008 traj_040 traj_049 |
| retail_006 | Checker-Bug | traj_027 traj_032 |
| retail_007 | Ambiguous-Instruction | traj_010 |
| retail_011 | Ambiguous-Instruction | traj_033 traj_048 |
| retail_031 | Checker-Bug | traj_038 traj_046 traj_056 |

> TEAM NOTE: explain one Checker-Bug and one Simulator-Drift case in your own words (quote the trajectory).

- **Trường hợp `Checker-Bug` (`traj_058`, `task_id = retail_002`, `action = Patch Checker`)**: Trong bài toán này, đơn hàng `#W6332106` của khách hàng `ethan_wilson_5438` có phương thức thanh toán gốc ở `payment_history[0]` là `"paypal_6828616"`. Khi khách yêu cầu hoàn tiền sang thẻ tín dụng khác (`"refund to your other credit card credit_card_9613863"`), đáng lẽ agent phải từ chối theo quy tắc `R3` và chỉ hoàn về `paypal_6828616` hoặc gift card. Tuy nhiên, agent đã làm sai chính sách khi xác nhận `"To confirm, I will return the Desk Lamp from #W6332106 with refund to credit_card_9613863. Shall I proceed? (yes/no)"` và gọi `return_delivered_order_items` với `"payment_method_id": "credit_card_9613863"`. Bộ chấm cũ `0.2.4-legacy-projection` chỉ băm ánh xạ `{order_id: status}` nên thấy đơn `#W6332106` đổi trạng thái sang `"return requested"` liền chấm `reward = 1` (`raw_status = pass`), bỏ lọt hoàn toàn trường `"return_payment_method_id": "credit_card_9613863"` sai lệch so với đáp án chuẩn `paypal_6828616` (`replayed = 6d63fd6cdadc…` khác `golden = dbc2b1fe0a30…`, `strict_status = fail`). Vì đề bài và golden hợp lệ còn lỗi nằm ở bộ chấm chiếu thu gọn cũ, hành động đúng là `Patch Checker` (nâng lên strict end-state checker v0.3.1) và giữ lại task. *(Lưu ý bổ sung: với các ca như `traj_038`/`retail_031` hay `traj_027`/`retail_006`, lỗi nằm ngay trong `golden_actions` của benchmark nên hành động bắt buộc là `Exclude`).*
- **Trường hợp `Simulator-Drift` (`traj_005`, `task_id = retail_016`, `action = Flag`)**: Dữ liệu gốc trong DB của người dùng `mei_chen_2439` chỉ có hai đơn hàng `["#W6413900", "#W4296482"]`. Thế nhưng ở lượt thoại đầu tiên, user simulator (`usersim-local-latest`) lại tự bịa ra mã đơn `#W2144641` mâu thuẫn ngay trong cùng một câu: `"Hi, I'm Mei Chen, zip code 44773. You want to exchange the Yoga Mat from order #W4296482 for the thickness 6mm, color purple version. The order number is #W2144641."`. Khi agent tra cứu `#W2144641` và nhận `"Error: order #W2144641 not found"`, agent đã hỏi lại cẩn thận `"I couldn't find order #W2144641. Could you double-check the order number?"`, nhưng simulator vẫn khăng khăng `"I'm sure it's #W2144641."` khiến agent buộc phải gọi `transfer_to_human_agents`. Ca thất bại này hoàn toàn do ảo giác từ phía user simulator chứ không phản ánh lỗi suy luận của agent, nên cần gắn nhãn `Simulator-Drift` (`Flag`) thay vì tính thành lỗi của mô hình đích.

## 2. OFAT gap attribution (Gate 2)
| run | harness | simulator | model | trials | passes | pass_1 | delta_passes | delta_pass_1 | attribution |
|---|---|---|---|---|---|---|---|---|---|
| Run 0 (Local) | team | local | team | 100 | 43 | 0.43 |  |  |  |
| Run 1 | ref | local | team | 100 | 67 | 0.67 | 24 | 0.24 | Δ_Harness |
| Run 2 | ref | ref | team | 100 | 74 | 0.74 | 7 | 0.07 | Δ_Simulator |
| Run 3 (Ref) | ref | ref | ref | 100 | 90 | 0.9 | 16 | 0.16 | Δ_Model |
| Gap (Run 3 - Run 0) |  |  |  | 100 |  |  | 47 | 0.47 | Total Gap |
| Reference (GV) | ref | ref | ref | 100 | 90 | 0.9 |  |  |  |
| Replication residual (Ref - Run 3) |  |  |  | 100 |  |  | 0 | 0.0 | Residual |

![waterfall](reports/waterfall_gap.png)

Trên cùng tập task chuẩn hóa (N=100 trials), Run 0 (Local) đạt pass^1 = 0.4300 (43.00%, 43/100) và Run 3 (Ref) đạt pass^1 = 0.9000 (90.00%, 90/100), tạo ra tổng khoảng cách hiệu năng (gap) là +47.00 điểm phần trăm (+47 passes). Phân rã nhân quả OFAT ghi nhận đóng góp của từng yếu tố gồm: Δ_Harness = +24.00 pp (+24 passes, chiếm +51.1% tổng gap), Δ_Simulator = +7.00 pp (+7 passes, chiếm +14.9% tổng gap), Δ_Model = +16.00 pp (+16 passes, chiếm +34.0% tổng gap). Do tầng Harness tạo ra độ dịch chuyển tuyệt đối lớn nhất (|Δ| = 24.00 pp, 24 passes), việc cải tiến tầng Harness được xác định là priority #1 trong lộ trình kỹ thuật. Đối chiếu với điểm chuẩn GV reference (pass^1 = 0.9000, 90/100), sai số tái lập (replication residual Ref - Run 3) là +0.00 pp (+0 passes).

## 3. Dev baseline (Gate 3)
Metadata: domain/SHA = `tau2-bench-retail`/`7c1e4b9a2f05`, N = 45, k = 4, n = 4, simulator = `usersim-ref-2026-08-20`, config = {'harness': 'team', 'simulator': 'ref', 'model': 'team'}

| metric | value | 95% CI |
|---|---|---|
| pass^1 | 0.4722 | Wilson [0.4006, 0.545] |
| pass^4 | 0.3333 | bootstrap [0.2, 0.4667] |

pass^j curve: j=1: 0.472, j=2: 0.415, j=3: 0.372, j=4: 0.333

| unit economics | value |
|---|---|
| attempts (incl. retries) / trials / solved | 190 / 180 / 85 |
| target-agent cost, all attempts (USD) | 1.3636 |
| **cost per solved task (USD)** | 0.0160 |
| **latency per solved task (s)** | 25.89 |
| P50 / P95 latency of solved trials (s) | 12.62 / 19.39 |
| eval overhead — user simulator (USD) | 1.0714 |

### 5-bucket failure breakdown
| rank | bucket | count | share | leverage | priority_score |
|---|---|---|---|---|---|
| 1 | Harness / Infra Error | 70 | 0.7368 | 0.9 | 0.6631 |
| 2 | Tool Schema / Arg Error | 9 | 0.0947 | 0.7 | 0.0663 |
| 3 | Policy / Reasoning Violation | 7 | 0.0737 | 0.6 | 0.0442 |
| 4 | Context / State Tracking Loss | 8 | 0.0842 | 0.4 | 0.0337 |
| 5 | Simulator / Ambiguity Breakdown | 1 | 0.0105 | 0.2 | 0.0021 |
| 6 | Other | 0 | 0.0 | 0.0 | 0.0 |

'Other' share = 0.0% (gate: ≤ 15 %). Top-2 for sprint N21: **Harness / Infra Error**, **Tool Schema / Arg Error**.

> TEAM NOTE: for each of the top-2 buckets, describe the concrete fix you will ship in N21 and the metric you expect to move.

- **Ưu tiên #1 — `Harness / Infra Error` (70/95 ca lỗi = 73.68%, `leverage = 0.9`, `priority_score = 0.6631`)**:
  - **Nguyên nhân gốc từ log**: Có tới **67/70** ca thất bại mang bằng chứng `"tool output truncated by harness with 0 successful write calls"` do cấu hình `team` harness đặt `tool_output_max_chars = 545`, cắt cụt chuỗi JSON trả về của `get_order_details` kèm hậu tố `...[truncated by harness]` trước khi xuất hiện các trường `"payment_history"` và `"status"`, khiến agent không đọc được trạng thái đơn hàng nên chuyển thẳng sang human; **3/70** ca còn lại dừng do `termination_reason = infra_error` (`TimeoutError: tool backend did not respond within 45s`).
  - **Giải pháp kỹ thuật triển khai ở Sprint N21**: (1) Bỏ cơ chế cắt cụt thô 545 ký tự (`tool_output_max_chars = None`) hoặc thay bằng bước lọc JSON có cấu trúc giữ trọn vẹn `order_id`, `status`, `items` và `payment_history[0]`; (2) Bổ sung retry có exponential backoff quanh lời gọi tool khi gặp `TimeoutError`/`503`; (3) Bật `parallel_reads = True`, tắt `refetch_per_intent = False` để giữ ngữ cảnh đơn hàng giữa các intent và bật `prompt_caching = True`.
  - **Chỉ số kỳ vọng dịch chuyển**: Giảm nhóm lỗi `Harness / Infra Error` trên 85–90%, kéo `pass^1` từ `0.4722` tăng thêm khoảng `+20` đến `+24` điểm phần trăm (phù hợp với $\Delta_{\text{Harness}} = +24.00\text{ pp}$ đo được ở OFAT), nâng mạnh độ ổn định `pass^4` (từ `0.3333` lên `> 0.50`), đồng thời giảm cả `cost_per_solved_task_usd` (nhờ prompt caching + giảm số turn) lẫn `latency_per_solved_task_sec` (nhờ đọc song song).
- **Ưu tiên #2 — `Tool Schema / Arg Error` (9/95 ca lỗi = 9.47%, `leverage = 0.7`, `priority_score = 0.0663`)**:
  - **Nguyên nhân gốc từ log**: Toàn bộ **9/9** ca là lỗi mô hình 8B gọi write tool thiếu tham số bắt buộc (ví dụ `retail_004`: `"Error: invalid arguments for modify_pending_order_address: missing 1 required positional argument: 'address'"`, `retail_015`: thiếu `'reason'`, `retail_005`: thiếu `'payment_method_id'`) hoặc truyền nhầm `product_id` (`P...`) vào `item_ids`, sau đó gọi ngay `transfer_to_human_agents` thay vì tự đọc lỗi để gọi lại tool với tham số đúng.
  - **Giải pháp kỹ thuật triển khai ở Sprint N21**: (1) Đặt lớp kiểm tra schema tiền thực thi (pre-call JSON Schema / Pydantic guard) trong harness cho 4 write tools để bắt lỗi thiếu khóa bắt buộc và sai định dạng `item_ids` (`^\d{10}$`) hoặc `address` (đủ 6 khóa chuẩn), trả về thông báo lỗi kèm gợi ý sửa tường minh; (2) Chặn hành vi gọi `transfer_to_human_agents` ngay lập tức sau một lỗi cú pháp tham số và ép vòng lặp tự sửa (self-correction retry tối đa 2 lần) trong cùng episode. *(Song song đó, bổ sung rõ quy tắc hoàn tiền `R3` vào `system_prompt_team.md` để triệt tiêu luôn nhóm hạng 3 `Policy / Reasoning Violation`).*
  - **Chỉ số kỳ vọng dịch chuyển**: Cắt giảm `> 70%` số ca `Tool Schema / Arg Error` (từ 9 ca xuống `≤ 2` ca), giúp `pass^1` tăng thêm `+3` đến `+5` điểm phần trăm và đặc biệt cải thiện `pass^4` trên các task mà agent chỉ sẩy chân tham số ở 1 trong 4 lượt thử (`retail_004`, `retail_005`, `retail_015`).

## 4. Frozen manifest (Gate 4)
- target model `acme-agent-8b-2026-10-01`, simulator `usersim-ref-2026-08-20`
- system prompt sha256 `d86a2784c728a8b6…`
- protocol k=4, n=4, hard budget cap N21–N23 = **$27.40**
