# Prompt review thiết kế Omni Backfill Calendar

Hãy review đề xuất **Backfill Calendar và theo dõi blocker** cho Omni với vai trò reviewer độc lập. Tôi muốn biết PostgreSQL hiện có đủ để tô màu theo coverage và xác định job nào đang chờ service nào hay không. Đánh giá thêm liệu có thể thử Grafana ngay trong môi trường local để nhìn bottleneck toàn pipeline. Phạm vi công việc là review thiết kế ở chế độ chỉ đọc. Nếu có checkout, đọc `AGENTS.md`, đối chiếu trực tiếp source và nêu bằng chứng `path:line`. Nếu chỉ có prompt này, ghi rõ kết luận nào dựa trên giả định và chỉ ra source cần kiểm tra.

## Bối cảnh Omni

Omni là nền tảng nghiên cứu và phân tích thị trường chứng khoán Việt Nam trong Nx monorepo. **Platform** (`apps/core`, Java 21/Spring Boot) sở hữu job admission, atomic work, execution history và PostgreSQL readiness. **Ingestor** (Python) lấy dữ liệu EOD từ provider hoặc dùng lại giá đã lưu tùy policy. **Analyzer** (Python) tính Indicators và Signals từ các input đã được chốt theo attempt và phiên bản. Kafka vận chuyển lệnh và sự kiện. MinIO/Parquet chứa dữ liệu phân tích. **Query Service** phục vụ truy vấn dữ liệu. **Omni Console** (React/TypeScript/Tailwind) là UI nội bộ, hiện có `Work Operations → New backfill`, danh sách request và chi tiết request/work.

Backfill hiện hỗ trợ `SYNC_INDICATORS` và `SYNC_SIGNALS` theo khoảng ngày và sector. `SYNC_SYMBOLS` là snapshot danh mục hiện tại, nên nằm ngoài phạm vi lịch sử của MVP. API dùng `PREFER_EXISTING` hoặc `REFRESH` cho EOD. `PREFER_EXISTING` dùng hàng EOD đúng ngày nếu có và fetch khi thiếu. `REFRESH` yêu cầu fetch từ provider và fail nếu provider lỗi hoặc thiếu dữ liệu đúng ngày. Các request có thể chia sẻ attempt tương thích. Một EOD attempt pending có thể được nâng lên `REFRESH` trước khi dispatch theo điều kiện hiện hành. Vì vậy policy ở request và policy thực thi có thể khác nhau.

PostgreSQL là nguồn thẩm quyền cho readiness. Một output `READY` có bằng chứng cho các hàng cụ thể đã đăng ký, gắn với `atomicWorkId`, attempt và phiên bản. Work identity gồm loại work, key, ngày và tham số. Trạng thái request, `SUCCESS` đơn lẻ hoặc file Parquet tồn tại đều thiếu bằng chứng để tô xanh. Version/attempt của input đã được chốt là provenance. Việc upstream có phiên bản mới hơn không tự động làm output downstream cũ mất `READY`. Baseline lịch sử có thể thiếu producer provenance. Thiếu dữ liệu EOD đúng ngày không đủ để kết luận thị trường không giao dịch.

## Goal

Trong **Work Operations**, xem ngày dữ liệu nào đã sync theo sector, phân biệt `PREFER_EXISTING` với `REFRESH`, và tìm blocker theo **service, job type, bước và attempt**. Đánh giá Grafana cho câu hỏi bottleneck đang tập trung ở đâu trên toàn pipeline.

## Outcome

Lịch theo tháng với bộ lọc goal (`Indicators` hoặc `Signals`), sector level (mặc định 2) và một hay nhiều sector. Dùng lại danh mục sector và cách chọn sector hiện có. Gộp theo mã định danh symbol chuẩn để tránh đếm trùng. Bấm vào ngày để xem coverage, các mã còn thiếu, policy và attempt/request liên quan nếu có thể liên kết chính xác. Ngày của ô lịch là `businessDate`, theo quy ước ngày nghiệp vụ của Omni. Timestamp thực thi chỉ xuất hiện trong chi tiết.

MVP đề xuất dùng tập symbol active thuộc sector **tại thời điểm xem** làm mẫu số. Chuẩn hóa symbol theo `exchange-code`, gộp mã trùng và loại mã khỏi mẫu số cho ngày trước `listedDate` nếu ngày niêm yết có dữ liệu hợp lệ. Ngày niêm yết thiếu hoặc không hợp lệ giữ mã trong mẫu số và được ghi nhận để kiểm tra chất lượng dữ liệu. Số `READY` tính bằng giao giữa proof đúng scope và mẫu số. Trong chi tiết ngày, hiển thị số mã có `READY` ngoài mẫu số nếu có bằng chứng liên kết chúng với scope đã chọn, ví dụ membership đã đóng băng của request phù hợp. Membership của từng request dùng khi xem chi tiết request.

Nhãn lịch ghi rõ **Coverage theo danh mục hiện tại**. Mã chuyển ngành hoặc inactive có thể làm màu ngày cũ thay đổi ngay cả khi không có lượt sync mới. Lịch sử membership theo ngày cần nguồn dữ liệu có hiệu lực theo thời điểm. `listedDate`, membership của một request và snapshot danh mục hiện tại chỉ chứng minh từng phần. Nếu cần chứng nhận coverage theo danh mục lịch sử, đưa thành quyết định riêng sau khi xác minh nguồn dữ liệu.

| Hiển thị                      | Điều kiện cho goal, ngày và tập mã đã chọn                                                                                                             |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Xám                           | Có tập mã kỳ vọng nhưng chưa có mã nào có bằng chứng `READY` đúng scope.                                                                               |
| Xanh lá nhạt                  | Đủ `READY` và mọi EOD attempt đã chốt cho đúng ngày đều dùng `PREFER_EXISTING`. Nhãn cho biết policy có thể dùng EOD đã lưu và có thể fetch khi thiếu. |
| Xanh lá đậm                   | Đủ `READY` và mọi EOD attempt đã chốt cho đúng ngày đều dùng `REFRESH`.                                                                                |
| `Partial`                     | Mới đủ một phần, ví dụ `18/20 ready`. Chi tiết vẫn cho biết số lượng theo policy.                                                                      |
| `Mixed` hoặc `Policy unknown` | Coverage đã đủ nhưng có nhiều policy, hoặc còn ít nhất một lineage thiếu policy. Chi tiết hiện số lượng từng loại.                                     |
| Ngoài phạm vi                 | Cuối tuần, ngày tương lai hoặc bộ lọc có tập mã kỳ vọng rỗng.                                                                                          |

Loading và lỗi API có trạng thái riêng. Ngày trong tuần thiếu proof vẫn là thiếu coverage, kể cả khi có thể là ngày nghỉ lễ. Chỉ dùng trạng thái không giao dịch nếu có bằng chứng lịch giao dịch phù hợp với phạm vi được duyệt. Màu đi cùng nhãn và số lượng để người dùng đọc được trạng thái khi khó phân biệt màu.

Thứ tự ưu tiên cho dữ liệu tải thành công là ngoài phạm vi → xám (`ready=0`) → `Partial` (`ready<expected`) → đủ coverage thì `Policy unknown` → `Mixed` → xanh nhạt hoặc xanh đậm. Ngày hiện tại rơi vào ngày trong tuần thuộc phạm vi kể cả khi EOD chưa về. Dùng `businessDate` và ngày hiện tại theo `Asia/Ho_Chi_Minh` từ Platform, độc lập với múi giờ trình duyệt.

**Badge xanh dương · `Running`** hiển thị khi Platform ghi nhận ít nhất một attempt liên quan có `workerStarted=true` và execution còn `RUNNING`. Badge có số attempt riêng biệt, ví dụ `2 Running`, và xuất hiện cùng màu coverage. Ví dụ, ngày chưa có proof có thể hiện **xám + `2 Running`**, còn ngày đã có proof có thể hiện **xanh lá nhạt + `1 Running`** khi refresh đang chạy. Giải thích trong chú giải rằng `Running` nghĩa là đã thấy worker bắt đầu và chưa ghi nhận kết quả; worker có thể đã xong và completion còn chờ Platform. Khi chỉ có publish ACK hoặc `RUNNING` lịch sử thiếu receipt, hiển thị trạng thái quan sát được trong chi tiết ngày. Badge biến mất khi attempt chuyển terminal hoặc không còn trong phạm vi đã chọn. Xem phần [worker receipt](../references/009-indicators-backfill.md#request-settlement-and-worker-receipt---2026-11-06).

### Blocker trong chi tiết ngày

Giữ coverage và tiến độ attempt là hai thông tin độc lập. Ví dụ, `18/20 READY · 2 chờ upstream` mở ra danh sách mã, job type của bước đang chờ, upstream attempt đang chặn, mốc quan sát gần nhất và link đến request/work. Một ô vẫn có thể xanh đồng thời hiện `Refresh đang chờ dispatch` hoặc `Refresh thất bại` nếu proof cũ còn hợp lệ. Nếu chưa thấy attempt trong phạm vi, hiện `Chưa có attempt ghi nhận`. Nếu thiếu bằng chứng hoặc kết quả bị cắt, hiện `Chưa xác định` hoặc `Kết quả một phần`.

Tách **job đang chờ**, **bước đang chờ** và **service phụ trách bước đó** khỏi kết luận về nguyên nhân gốc. Gán service theo topology và bằng chứng hiện có. Với một dependency, hiển thị cả job đang bị chặn và upstream đang chặn nó. Theo các edge đã chốt và gộp theo `atomicAttemptId` để một upstream chia sẻ chỉ được tính một lần trong tổng số blocker. Số target bị ảnh hưởng là một chỉ số riêng.

| Bước quan sát được                           | Service / job type và giới hạn bằng chứng                                                                                                                |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Chờ upstream hoặc upstream fail              | Platform thấy dependency. Ví dụ `Analyzer / SYNC_SIGNALS` chờ `Analyzer / SYNC_INDICATORS`, lần tiếp tới `Ingestor / SYNC_STOCK_PRICE` nếu graph còn đủ. |
| Chờ dispatch, retry, outbox blocked          | Platform scheduler/outbox, kèm job type của attempt. Chỉ hiện lý do cụ thể khi có reason được ghi nhận.                                                  |
| Publish rồi, chưa thấy worker receipt        | Chặng Kafka → worker dự kiến (`Ingestor` hoặc `Analyzer`). Chưa quy trách nhiệm cho Kafka hay worker chỉ từ hai mốc này.                                 |
| Có worker receipt, chưa có completion commit | Biết service đã nhận job. Chưa biết đang chờ provider/Parquet, handler còn chạy hay completion đang chờ Platform consume.                                |
| Completion hoặc READY gặp lỗi                | Hiển thị reason có bằng chứng theo đúng attempt, gồm completion rejection nếu có. Tách kết quả terminal, proof lịch sử và proof đang có hiệu lực.        |

### Grafana có thể thử ngay đến đâu

Đề xuất **một thử nghiệm local song song với Calendar**, dùng Grafana OSS và PostgreSQL datasource tích hợp sẵn. Grafana dùng tài khoản riêng chỉ có `SELECT` trên nguồn projection được duyệt, kèm giới hạn phạm vi, refresh và query timeout. Không dùng tài khoản Platform. Thử trên fixture hoặc môi trường local được phép. Thay đổi Compose opt-in, quyền trên DB đang dùng và vận hành liên tục là các quyết định cần chốt riêng. Phạm vi thử nghiệm giữ nguyên luồng job và không cần Prometheus, Kafka exporter hay tracing mới.

- Dashboard đầu tiên gồm số attempt đang chờ và tuổi lâu nhất theo `stage × service × job type`, cùng bảng blocker đứng đầu và số target bị ảnh hưởng. Hiển thị `observedAt` và phân biệt số 0 với dữ liệu lỗi hoặc thiếu. Khi không xác định được service gây nghẽn, chỉ hiển thị chặng hoặc service đích dự kiến.
- Dùng chung định nghĩa và fixture phân loại với Work Operations. View được đề xuất dưới đây là nguồn quan sát theo attempt cho cả Platform và Grafana. Scope của Grafana có thể rộng hơn lịch theo sector. Chỉ đối chiếu số liệu khi scope và mốc quan sát tương đương.
- PostgreSQL cho phép xem snapshot hiện tại và tính khoảng thời gian từ event có timestamp. Xu hướng độ sâu hàng chờ cần lưu các mẫu định kỳ. Kafka lag theo consumer group có thể đối chiếu bằng `nx run omni:jobs-backlog`. Muốn hiển thị Kafka lag liên tục hoặc tách thời gian worker xử lý khỏi độ trễ completion, cần nguồn thu thập hoặc mốc bổ sung. Khoan kết luận stage cụ thể khi chỉ có `RUNNING`.
- Điều kiện giữ pilot là dữ liệu khớp Work Operations, phân biệt được ít nhất hai loại blocker trên fixture và không tạo truy vấn nặng khi refresh. Sau đó mới quyết định có cần time-series hoặc cảnh báo. Xem [Grafana PostgreSQL data source](https://grafana.com/docs/grafana/latest/datasources/postgres/configure/).

### View PostgreSQL dùng chung cho quan sát attempt

Đề xuất một `VIEW` thường, tên tạm `backfill_attempt_observations`, với **một dòng cho mỗi `atomicAttemptId` có membership backfill**. Dùng `EXISTS` hoặc nguồn đã gộp để shared attempt chỉ có một dòng. Các cột phục vụ lọc gồm `atomicWorkId`, ngày dữ liệu, work key, job type, trạng thái execution/outbox, worker receipt đã ghi nhận, effective policy EOD và nguồn bằng chứng của policy. View trả các mốc có thật như thời điểm tạo, publish và bắt đầu. Query tính tuổi từ mốc phù hợp và `observedAt` của lần đọc. Chỉ trả stage hoặc reason khi có bằng chứng. Service phụ trách hoặc service đích có thể suy ra từ job type và chặng, với `unknown` khi thiếu thông tin.

Platform dùng view sau khi xác định scope tháng, day, goal và work identity. Query coverage vẫn xác minh proof theo `output_work_ready_catalog` và các input đã đóng băng. Query chi tiết blocker theo graph dependency chỉ truy upstream của tập target được chọn. Grafana đọc các cột đã giới hạn quyền rồi tổng hợp stage/service/job type. View chỉ công bố giá trị policy đã chuẩn hóa và các trường chẩn đoán cần thiết. Raw payload, actor, lỗi thô và dữ liệu cấu hình phải nằm ngoài projection cấp cho Grafana. Dùng role chỉ có `SELECT` trên view đã duyệt và kiểm thử quyền với bảng nguồn.

View thường chạy truy vấn khi được đọc. Nó giúp chuẩn hóa cách diễn giải dữ liệu; hiệu năng vẫn phụ thuộc vào bộ lọc và cách join. Ưu tiên lọc tháng và work identity trước khi mở rộng lineage hoặc đọc payload, dùng chỉ mục khóa hiện có và kiểm tra phần scan thực tế bằng `EXPLAIN (ANALYZE, BUFFERS)` trong môi trường được phép. Nếu query đã giới hạn vẫn chậm, so sánh cách viết và index trước khi cân nhắc materialized view. Materialization cần quyết định riêng về độ trễ refresh, chi phí refresh và cách hiển thị dữ liệu cũ, đặc biệt với badge `Running`. Xem [PostgreSQL CREATE VIEW](https://www.postgresql.org/docs/16/sql-createview.html) và [materialized views](https://www.postgresql.org/docs/16/rules-materializedviews.html).

### Phương án materialized view cho Calendar

**Đề xuất thử `backfill_calendar_ready_mv` trên fixture.** Materialize phần tốn nhất là READY và policy lineage của output Indicators/Signals. Đọc live tiến độ, badge `Running` và blocker qua `backfill_attempt_observations`. Cách này giảm số lần lặp lại join READY/approvals/outbox khi người dùng đổi tháng hoặc sector, đồng thời giữ trạng thái job theo dữ liệu mới nhất mà đường đọc quan sát được. Truy vấn thăm dò 3,4 giây là baseline để so sánh, chưa phải thời gian refresh hay độ trễ của endpoint.

**Độ hạt và các khóa.** Mỗi dòng là một `atomicWorkId` của goal chuẩn đã có đủ target proof tại thời điểm snapshot, giữ producer attempt, execution, `businessDate`, goal, `workKey`, cùng policy `PREFER_EXISTING`, `REFRESH`, `Mixed` hoặc `Unknown`. Kiểm tra đủ các output bắt buộc và cùng producer attempt trước khi gộp dòng. Dùng unique index trên `atomicWorkId` và đo index lọc `(goal, businessDate, workKey)` theo truy vấn thực tế. Scope hiện tại lấy từ symbol/sector projection lúc đọc, sau đó giao với tập work identity dự kiến. Quy tắc này giữ nguyên ngữ nghĩa `Coverage theo danh mục hiện tại` và tránh nhân bản snapshot theo từng sector level. Các hàng chưa sync được suy ra từ tập kỳ vọng của tháng đã được snapshot hỗ trợ.

**Giới hạn thẩm quyền.** MV chỉ là snapshot phục vụ Console. READY sử dụng proof hiện hành trong `output_work_ready_catalog` tại thời điểm snapshot. Policy đi theo exact-attempt approvals và phiên bản đã chốt, đọc policy EOD theo envelope đã publish. Khi thiếu historical READY proof cho upstream `CANONICAL`, giữ `Unknown`. Calendar hiển thị mốc snapshot và thời điểm đọc trạng thái job riêng. Sau khi snapshot cũ vượt ngưỡng được duyệt, đánh dấu cũ rõ ràng. Tháng ngoài phạm vi materialize, snapshot chưa có hoặc dữ liệu không khả dụng cần trạng thái riêng thay vì trả ô xám như một kết quả kiểm tra coverage. Detail dùng đường đọc live và phải báo khi attempt/proof đã đổi kể từ snapshot.

**Refresh và vận hành.** Migration mới, nếu được duyệt, tạo MV và index. Thực hiện populate lần đầu trên fixture hoặc trong phiên vận hành đã chốt. Sau đó thử `REFRESH MATERIALIZED VIEW CONCURRENTLY` để người đọc tiếp tục dùng snapshot trước. PostgreSQL 16 yêu cầu MV đã populate và unique index dùng cột, áp dụng cho toàn bộ dòng. Mỗi lần refresh vẫn tính lại toàn bộ phạm vi. Bước đầu dùng refresh sau một backfill batch hoặc theo lệnh vận hành có chủ đích, tách khỏi transaction publish READY. Đánh giá cadence định kỳ sau khi có số đo. Dùng một refresh runner với khóa bỏ qua lần chạy trùng, timeout riêng, và lưu trạng thái refresh thành công cùng `snapshotAt`/scope sau khi snapshot commit. Nếu cần marker bền vững ngoài MV, thử cập nhật marker cùng transaction để reader không thấy mốc mới với snapshot cũ. Có thể ghi nhận `output_ready_revision` để phát hiện thay đổi nếu fixture chứng minh revision bao phủ đúng các nguồn cần theo dõi. Refresh lỗi giữ snapshot thành công trước và không cập nhật mốc freshness. Role đọc của Platform/Grafana chỉ cần `SELECT`; refresh đi qua role owner chuyên dụng theo PostgreSQL 16. Xem [PostgreSQL REFRESH MATERIALIZED VIEW](https://www.postgresql.org/docs/16/sql-refreshmaterializedview.html).

**Kế hoạch thực hiện nếu được duyệt.**

1. Trên PostgreSQL 16 cô lập, xây query chuẩn lọc một tháng và canonical work identity trước khi mở lineage. So sánh ba phương án trên cùng dữ liệu gồm query tối ưu chạy trực tiếp, query qua view thường, và query đọc MV. Sinh phạm vi đại diện cho 1.520 mã × khoảng 22 ngày trong tuần và dữ liệu lịch sử tăng dần. Đo p50/p95 đọc, `EXPLAIN (ANALYZE, BUFFERS)`, thời gian/dung lượng refresh, và ảnh hưởng tới kết nối đang đọc/ghi. Đo thêm khi tăng tần suất refresh.
2. Tạo MV thử nghiệm với khóa duy nhất và index lọc. Đối chiếu từng work identity, attempt và nhóm policy với query chuẩn trong một snapshot. Kiểm tra đủ cả hai nhánh Signals, refresh fail còn proof cũ, và trường hợp upstream `CANONICAL` thiếu historical proof.
3. Kiểm chứng vòng đời gồm populate, hai yêu cầu refresh trùng, timeout/lỗi refresh, đọc đồng thời, proof đổi giữa hai refresh và nguồn unavailable. Xác nhận badge và blocker đọc live trong suốt các tình huống đó. Rà quyền, dữ liệu cũ và query khi một tháng nằm ngoài scope.
4. Chốt phạm vi dữ liệu, ngân sách độ trễ và freshness dựa trên benchmark. Mốc thảo luận là p95 đọc tháng dưới 500 ms và snapshot sau mỗi batch chủ động, có thể điều chỉnh theo số đo. Chỉ chọn MV nếu lợi ích đọc đủ bù chi phí refresh và vận hành. Nếu cache toàn bộ lịch sử khiến refresh vượt ngân sách, thử cửa sổ được duyệt, với tháng cũ đọc theo đường query giới hạn hoặc báo ngoài phạm vi. Nếu cần cập nhật tăng dần thường xuyên, so sánh projection table cập nhật theo work identity ở quyết định thiết kế riêng.
5. Khi qua các gate, thêm migration và đọc MV sau cấu hình opt-in. Kiểm tra cả đường đọc trực tiếp trước khi bật. Nếu phải rollback, chuyển Calendar về đường đọc trực tiếp đã kiểm chứng hoặc trạng thái unavailable rõ ràng, rồi dừng refresh. Giữ object schema trong DB để đối soát. Thử nghiệm này không thay đổi vận hành theo phiên hoặc bật schedule dưới TD-020.

## Thiết kế đề xuất để review

1. **Xác minh dữ liệu.** Đối chiếu tập mã với logic scope của backfill, bao gồm active, sector level, exchange và biến thể goal/parameters. Kiểm tra một mẫu PostgreSQL được phép hoặc fixture cô lập gồm cả output mới và lịch sử. Xác định tỷ lệ proof/policy có thể truy vết và cách hiện phần thiếu provenance.
2. **Đọc coverage tại Platform.** Đề xuất `GET /api/v1/jobs/backfills/coverage` với đúng một tháng mỗi lần, goal chuẩn, sector level 1–4 và tối đa 100 sector codes như backfill. Tính cả tháng bằng truy vấn set-based, group theo `businessDate` trong một snapshot nhất quán. Chi tiết ngày dùng truy vấn có giới hạn và phân trang. Tái sử dụng quyền operator hiện có, kiểm thử truy cập qua trusted proxy, truy cập thiếu identity và khả năng client giả header ở biên proxy. Đo `EXPLAIN` trên tháng khoảng 22 ngày trong tuần với toàn bộ mã active và tập sector level 2 lớn nhất được hỗ trợ trước khi bàn index/migration.
3. **Chọn proof và policy.** Resolve goal/preset/parameters bằng cùng quy tắc và hàm canonical `atomicWorkId` của đường backfill. Match đúng work type, key, `businessDate`, bộ tham số và những output bắt buộc. Với target dùng proof hiện hành trong `output_work_ready_catalog`. Với input được đóng băng, match attempt, dataset, partition và `dataVersion` từ approvals, kể cả proof versioned đã bị thay thế trong `output_work_ready_attempt_catalog`. Nếu binding thiếu hoặc mâu thuẫn, policy là `unknown`.

   MVP tô màu theo **mọi EOD attempt đã chốt cho đúng ngày đang xem**. Với Signals, kiểm tra cả nhánh EOD trực tiếp lẫn nhánh qua Indicators nếu được khai báo, rồi gộp theo attempt. EOD lookback có thể tham gia phép tính, nhưng màu không chứng nhận policy của các hàng trước ngày đó. Với cùng một symbol, nếu các nhánh EOD có policy khác nhau thì tính là `mixed`, nếu còn nhánh thiếu bằng chứng thì tính là `unknown`. Response ngày có count `mixed` riêng để tổng các nhóm khớp `ready`.

   Đọc effective policy EOD theo payload được publish của đúng execution, áp dụng `dispatchDataPolicy` hợp lệ của parent theo cách Platform dựng lại envelope lúc dispatch. `backfillPolicy.dataPolicy` trong execution metadata có thể dùng để đối chiếu khi có. Chỉ dùng dữ liệu legacy khi mapping đã được chứng minh khớp hành vi worker tương ứng; nếu thiếu bằng chứng hoặc có mâu thuẫn ngoài promotion hợp lệ thì trả `unknown`. Mặc định dùng lúc tìm attempt có thể chia sẻ không dùng để tô màu lịch sử. Chi tiết hiển thị requested policy và effective policy khi liên kết chính xác request với attempt. Refresh fail giữ màu theo proof hiện hành và hiện trạng thái refresh ở chi tiết.

4. **Thêm lịch, badge Running và blocker trong Console.** Điều hướng tháng, bộ lọc goal/sector, chú giải và chi tiết ngày. Đổi filter nhanh cần giữ kết quả đúng với bộ lọc hiện tại. Tóm tắt theo ngày có số attempt `Running` trong phạm vi đã chọn, gộp theo `atomicAttemptId` kể cả upstream chia sẻ và gắn với các target của đúng ngày. Nối chi tiết ngày tới các attempt và upstream đã chốt, trả blocker có bằng chứng cùng thời điểm quan sát. Dùng lại cơ chế refresh của Work Operations nếu phù hợp.
5. **Thử Grafana local.** Chạy các panel PostgreSQL trên fixture có blocker thuộc nhiều stage, so sánh số lượng/tuổi với Work Operations và đo chi phí query. Nếu còn mơ hồ ở chặng worker/completion, ghi rõ mốc thiếu trước khi đề xuất instrumentation mới.

## Dataset Outputs

No analytical dataset output.

## Metadata Outputs

No dataset metadata output.

## Algorithm Feature Outputs

No direct algorithm feature output.

## Algorithms Unlocked

Không có thuật toán phân tích mới. Lịch hỗ trợ xác định phạm vi dữ liệu cần backfill.

## Contract Impact

- **Platform và Console** là producer và consumer của HTTP read API bổ sung. Xác minh quyền truy cập, giới hạn input, dữ liệu cho phép xuất hiện trong chi tiết và khả năng query nhất quán khi một `READY` pointer vừa cập nhật.
- **PostgreSQL** đề xuất view chỉ đọc dùng chung cho Platform/Grafana và một phương án MV riêng cho snapshot coverage. Nếu được duyệt sau benchmark, thêm các object đọc, index của MV và trạng thái refresh cần thiết bằng migration mới. Giữ nguyên schema bảng nghiệp vụ và view READY hiện có. Refresh, quyền DB và cấu hình rollout là các quyết định riêng.
- **Ingestor, Analyzer và Query Service** ngoài phạm vi sửa vì lịch hiển thị proof và provenance đã có. Reviewer kiểm tra lại giả định này nếu thiếu dữ liệu nguồn.
- MVP Console giữ nguyên Kafka/service-to-service protobuf, public Java/Python APIs ngoài HTTP endpoint đề xuất, object-storage JSON manifests, đường dẫn lưu trữ và dataset ownership. Pilot Grafana/MV nếu được duyệt bổ sung cấu hình opt-in cho datasource hoặc đường đọc và refresh của Calendar, với quyền phù hợp. Luồng ghi READY-last, scheduler nghiệp vụ, job activation và rollout TD-020 giữ nguyên.

## Repository Guidance Updates

Khi implementation được duyệt, cập nhật hướng dẫn Work Operations/API trong Console và Platform cùng các tài liệu tham chiếu trực tiếp. Kiểm tra docs index, flow, database, architecture, ADR, deployment, roadmap và hướng dẫn agent theo phạm vi thực tế. Với thiết kế hiện tại, `AGENTS.md`, `CLAUDE.md` và Roo rules chỉ cần sửa nếu workflow hoặc tooling dành cho agent thay đổi. Bản này phục vụ review thiết kế trước khi chốt phạm vi và roadmap.

## Verification

- **Platform** dùng test controller và fixture PostgreSQL cho authorization, validation, canonical goal/parameters, trùng mã giữa sector, partial, mixed, unknown, baseline, attempt chia sẻ/nâng policy, refresh thất bại hoặc refresh thành công nhưng downstream chưa `READY`, và frozen input có lịch sử versioned. Kiểm tra query plan và giới hạn thời gian phản hồi trên phạm vi đại diện.
- Fixture phải có mã niêm yết sau ngày đang xem, mã đổi sector hoặc inactive, `listedDate` thiếu, proof ngoài tập, proof đúng goal nhưng sai parameters, Signals có hai nhánh EOD khác policy, EOD lookback ở ngày khác, và metadata legacy không đủ để suy ra policy. Kiểm thử đủ coverage khi có cả mixed và unknown, thay đổi proof trong lúc đọc, và ngày hiện tại khi API/UI ở múi giờ khác.
- **Console** test điều hướng tháng, phạm vi ngày, lọc goal/sector, phản hồi đến sai thứ tự, màu/nhãn, chi tiết và lỗi tải. Kiểm tra thao tác bàn phím và lịch trên desktop/mobile.
- **Running** test receipt cùng `RUNNING`, chỉ có publish ACK, `RUNNING` legacy thiếu receipt, shared attempt, đổi filter, attempt chuyển terminal và refresh trong khi proof cũ vẫn còn. Kiểm tra badge không đổi màu coverage.
- **Blocker/Grafana** dùng fixture có upstream fail, shared attempt, outbox retry, publish chưa có receipt, receipt chưa có completion commit và refresh fail trong khi proof cũ còn hiệu lực. So khớp `stage/service/job type` và số target bị ảnh hưởng giữa chi tiết ngày và dashboard tổng hợp trong cùng scope. Kiểm tra giới hạn quyền đọc, query plan, lỗi datasource và chi phí refresh nếu chạy pilot.
- **View** kiểm tra một dòng mỗi attempt, quyền `SELECT` riêng, outbox đã publish, parent overlay, policy legacy/unknown và không trộn proof giữa hai attempt. Đo truy vấn cả tháng và truy vấn Grafana khi lọc hẹp. Xác nhận stage cập nhật sau khi attempt chuyển terminal.
- **MV nếu chọn** đối chiếu với truy vấn chuẩn ở cùng snapshot, kiểm thử freshness, concurrent refresh, failure/rollback và độ trễ/dung lượng khi dữ liệu tăng. Nghiệm thu badge và blocker từ đường live trong lúc refresh chạy hoặc thất bại.
- Dùng các Nx target được khai báo của `platform` và `omni-console`. Khi chuẩn bị rollout, lập ma trận acceptance/source/test và ghi coverage cho logic quan trọng theo repo gate, mặc định tối thiểu 80% line và 80% branch khi có instrumentation.

**Số đo thăm dò PostgreSQL local, 2026-11-28.** Cả 1.520 mã active có `listedDate` hợp lệ và sector cấp 2. Khi dùng published outbox, truy được `PREFER_EXISTING` cho 2.836/2.836 Indicators tháng 10. Trong cùng tháng, 263/264 Signals còn `Unknown` theo quy tắc strict vì upstream `CANONICAL` có registration đúng nhưng thiếu historical READY promotion proof. Truy vấn thử hai tháng timeout ở 10 giây. Truy vấn thử riêng tháng 10, có tùy chọn planner trong giao dịch, khoảng 3,4 giây. Các phép đo này chưa bao gồm toàn bộ scope/preset của API. Không quan sát thấy backfill `PENDING` hoặc `RUNNING` trong lần kiểm tra, nên cần fixture để đánh giá badge và blocker đang hoạt động.

**Prototype local, 2026-11-28.** Calendar và hai route đọc Platform đã có source. Local PostgreSQL có `backfill_calendar.ready` với 5.961 dòng. Truy vấn SQL tháng với 33.268 khóa thử mất 30–71 ms qua 10 lần. Refresh concurrent mất 30,3 giây ở cấu hình planner mặc định. Gate `BACKFILL-CALENDAR-PROTOTYPE-20261128` pass 2/2 cho phạm vi Console và Platform đã chạy. Chrome dùng API fixture ở 1.440 px và 390 px. Fixture PostgreSQL cô lập kiểm tra mẫu số, preset, revision snapshot, attempt chờ upstream và badge Running dựa trên receipt fixture. Chưa đo HTTP đầu-cuối trên DB local hoặc xác nhận badge bằng job đang chạy thật. Xem [setup và benchmark](../../database/diagnostics/backfill-calendar/README.md). Migration và refresh định kỳ vẫn để sau.

## Acceptance Criteria

- Mỗi ô phản ánh đúng ngày dữ liệu, goal và tập mã kỳ vọng đang chọn. Một mã thiếu `READY` giữ ô ở trạng thái partial hoặc chưa sync.
- Xanh đậm chỉ xuất hiện khi mọi mã thuộc mẫu số có đủ proof `READY` đúng canonical identity và tất cả nhánh EOD đã chốt cho đúng ngày có effective policy `REFRESH`. Refresh lỗi, chỉ hoàn thành EOD hoặc thiếu policy ở một nhánh giữ kết quả theo quy tắc màu đã nêu.
- Proof thiếu policy, request/attempt không khớp, bộ lọc rỗng và lỗi API có kết quả rõ ràng. Đổi tháng hoặc sector không hiển thị kết quả cũ dưới bộ lọc mới.
- API phân quyền và giới hạn phạm vi, có bằng chứng truy vấn phù hợp với tháng nhiều mã. Hướng dẫn sử dụng mô tả quy tắc tô màu và mẫu số coverage.
- Chi tiết ngày chỉ ra job type, service phụ trách/chặng đang chờ và attempt liên quan khi có bằng chứng. Một upstream chia sẻ được tính một lần, kể cả khi chặn nhiều target. Trạng thái thiếu bằng chứng không bị quy thành lỗi của service cụ thể.
- Badge xanh dương chỉ đếm attempt trong phạm vi có receipt đã bắt đầu và trạng thái chưa hoàn tất theo quy tắc `Running`. Màu coverage vẫn phản ánh proof hiện hành.
- Nếu pilot được duyệt, Grafana xác định được stage/service/job type có backlog trên fixture và drill-down tới Work Operations khi có định danh phù hợp. Grafana và Console thống nhất trong cùng scope và cùng mốc quan sát.
- Nếu chọn MV, kết quả match truy vấn chuẩn tại cùng snapshot, API công bố mốc freshness và phạm vi dữ liệu có thể đọc. Refresh lỗi giữ kết quả thành công trước. Phiên bản thử nghiệm đáp ứng ngân sách đọc, refresh và tác động lên DB đã được chốt.

## Đối chiếu review F1–F8 với source

- **F1 · Membership.** `GraphWorkRequestService.java:219` và `:246` kiểm tra symbol active và đọc mã chuẩn `exchange-code` từ danh mục hiện tại. `SymbolUpsertConsumer.java:204` lưu `listedDate` khi có. Tiếp thu phép giao và mốc niêm yết. Điều kiện chặn màu dựa trên mã từng thuộc sector cần lịch sử có hiệu lực theo ngày, chưa chứng minh được từ các projection đã kiểm tra. Mẫu số lịch sử vẫn là quyết định mở.
- **F2 và F4 · Lineage và identity.** `StaticTopologyDeclaration.java:19`–`:40` khai báo phụ thuộc Indicators và Signals. `GraphWorkExpansion.java:287` và `:319` giữ đúng ngày cho upstream phân tích. `apps/analyzer/app/signals/handler.py:104` đọc EOD trực tiếp, còn `apps/analyzer/app/indicators/handler.py:79` cắt frame tới ngày nghiệp vụ trước khi tính. `OutputWorkReadiness.java:44` và V26 cung cấp đường đọc proof hiện tại và theo attempt. Chọn exact-day policy qua mọi nhánh đã chốt, gắn nhãn giới hạn lookback và yêu cầu canonical identity đầy đủ.
- **F3 và F6 · Effective policy.** `GraphWorkRequestService.java:464` ưu tiên overlay trong logic chia sẻ, `SchedulerOutboxService.java:345` dựng lại envelope từ payload và overlay. Probe local xác nhận policy hiện đại có trong published outbox. Worker tại `apps/ingestor/app/handlers/stock_prices.py:107` có nhánh tương thích legacy riêng. Chú giải `PREFER_EXISTING` phản ánh khả năng dùng lại và fetch khi thiếu.
- **F5 · Hiệu năng.** Đưa set-based query, giới hạn scope, phân trang và snapshot nhất quán vào plan. Probe local cho thấy join lineage diện rộng chậm. Cần benchmark query đã lọc trên view đề xuất trước khi quyết định index hay materialization.
- **F7 và F8 · Trạng thái và quyền đọc.** `WorkExpansion.java:37` định nghĩa múi giờ `Asia/Ho_Chi_Minh`. `SecurityConfig.java:17` và `TrustedOperatorHeaderFilter.java:36` xác nhận cơ chế xác thực cho route jobs. Thêm thứ tự trạng thái vào plan và yêu cầu test biên trusted proxy cùng route mới.
- **Blocker và Grafana.** Review F1–F8 tập trung vào coverage, lineage và API. Giữ đề xuất blocker và pilot local để review tiếp, với tiêu chí riêng về attribution, phân biệt thiếu dữ liệu, và đối chiếu số liệu.

## Nguồn kiểm chứng

Các đường dẫn nguồn dưới đây tính từ root checkout Omni.

- Quy tắc repo và tài liệu canonical gồm `AGENTS.md`, `docs/README.md`, `docs/development/001-where-to-change.md`, `docs/governance/001-implementation-plan-standard.md`, `docs/architecture/001-system-overview.md` và `docs/architecture/flows/007-p14-end-to-end.md`.
- Hợp đồng và guardrail gồm `docs/references/009-indicators-backfill.md`, `docs/references/013-backfill-attempt-and-data-policy.md`, `docs/references/007-p14-i10-work-identity.md`, `docs/references/020-i10-postgres-only-cutover.md` và `docs/adr/008-postgres-output-readiness.md`.
- Điểm vào Platform gồm `apps/core/src/main/java/com/omni/platform/modules/scheduler/controllers/IndicatorBackfillController.java`, `apps/core/src/main/java/com/omni/platform/modules/scheduler/controllers/GraphWorkOperationsController.java`, `apps/core/src/main/java/com/omni/platform/modules/scheduler/work/GraphWorkRequestService.java` và `apps/core/src/main/java/com/omni/platform/modules/scheduler/metadata/OutputWorkReadiness.java`.
- PostgreSQL gồm `docs/contracts/003-database.md`, `database/migrations/V17__shared_atomic_work.sql`, `database/migrations/V23__output_work_readiness.sql` và `database/migrations/V26__versioned_output_storage.sql`. Đối chiếu migration sau nếu schema hiện tại đã thay đổi.
- Console gồm `apps/omni-console/src/operations/WorkOperations.tsx`, `apps/omni-console/src/operations/BackfillForm.tsx`, `apps/omni-console/src/operations/api.ts`, `apps/omni-console/README.md` và `apps/omni-console/project.json`.
- Blocker và hạ tầng gồm `apps/core/src/main/resources/diagnostics/p14/snapshot.sql`, `apps/core/src/main/resources/diagnostics/p14/published_unfinished.sql`, `apps/core/src/main/java/com/omni/platform/modules/scheduler/metadata/WorkerCompletionStore.java`, `docs/technical-debt/018-execution-watchdog-observation.md`, `docs/technical-debt/020-session-runtime-operations.md`, `docs/plans/LOG-polyglot-logging/README.md`, `tools/jobs_backlog.md` và `docker-compose.infra.yaml`.
- Nguồn bổ sung cho F1–F8 gồm `apps/core/src/main/java/com/omni/platform/modules/scheduler/consumers/SymbolUpsertConsumer.java`, `apps/core/src/main/java/com/omni/platform/modules/scheduler/topology/StaticTopologyDeclaration.java`, `apps/core/src/main/java/com/omni/platform/modules/scheduler/expansion/GraphWorkExpansion.java`, `apps/core/src/main/java/com/omni/platform/modules/scheduler/expansion/WorkExpansion.java`, `apps/core/src/main/java/com/omni/platform/modules/scheduler/services/SchedulerOutboxService.java`, `apps/core/src/main/java/com/omni/platform/shared/infrastructure/securities/SecurityConfig.java`, `apps/core/src/main/java/com/omni/platform/shared/infrastructure/securities/TrustedOperatorHeaderFilter.java`, `apps/analyzer/app/indicators/handler.py`, `apps/analyzer/app/signals/handler.py` và `apps/ingestor/app/handlers/stock_prices.py`.

## Kết quả review tôi cần

1. **Kết luận** dùng một trong `Approve`, `Approve with changes`, `Revise` và nêu lý do chính trong tối đa ba câu.
2. **Findings** xếp theo mức độ. Mỗi finding ghi `severity`, `path:line` hoặc bằng chứng tương ứng, tình huống cụ thể, tác động và sửa đổi nhỏ nhất. Ưu tiên phản ví dụ có thể tô xanh sai, làm ngày cũ đổi nghĩa hoặc khiến API chậm. Nếu không có defect có thể hành động, nói rõ phạm vi đã kiểm tra và giới hạn.
3. **Quyết định cần owner chốt** nêu rõ ảnh hưởng của từng lựa chọn. Hãy xem kỹ membership hiện tại so với membership lịch sử, màu theo output hiện tại so với attempt refresh gần nhất, cách hiển thị partial/mixed/unknown, điều kiện làm pilot Grafana và điều kiện chọn MV sau benchmark. Với MV, review độ hạt, freshness, toàn bộ chi phí refresh và đường fallback. Với Grafana, chốt dữ liệu nào có thể hiển thị ngay, dữ liệu nào cần thu thập thêm, và bằng chứng nào mới đủ để quy nguyên nhân cho một service.
4. **Plan đã hiệu chỉnh** tối đa năm bước, có nguồn dữ liệu cụ thể, test quan trọng và cách kiểm chứng giả định PostgreSQL đủ dùng. Nêu phần nào đã xác nhận từ source, phần nào cần dữ liệu hoặc đo đạc. Nếu dùng code-review-graph, báo rõ khi index lệch HEAD, kết quả bị cắt hoặc call site chưa được resolve.
