# Tóm tắt cho chủ tài khoản - 24/12/2026

## Kết luận
**Chưa nên chạy tiền thật.** Hệ thống vẫn có lãi trong mô phỏng 5 năm, nhưng 75 ngày gần nhất (dữ liệu nó chưa từng thấy) cho kết quả lỗ, và đêm nay tôi tìm ra một lỗi vận hành có thể làm mất sạch tài khoản nếu máy tắt. Lỗi đó đã sửa.

## 1. Chuyện gì đã xảy ra từ tháng 10
- Máy tắt ngày 12/10 và không dịch vụ nào tự bật lại, nên **không có dữ liệu chạy thử (paper) nào từ 12/10 đến 23/12**. Kế hoạch 26 tuần chạy thử phải tính lại từ đầu.
- Tôi đã bù dữ liệu còn thiếu, bật lại các dịch vụ và đưa sổ paper về đúng trạng thái trước khi máy tắt. Khoảng trống được ghi rõ trong nhật ký; bản gốc còn trong `artifacts/bot/_outage_20261224`.

## 2. Kết quả trên 75 ngày chưa từng thấy (09/10 - 23/12)
Đây là phát lại luật đã đóng băng trên giá thật, có tính phí, không phải chạy trực tiếp.

| Hệ thống | Lãi/lỗ | Sụt giảm lớn nhất |
|---|---|---|
| BOT đang chọn (G2: lệnh theo xu hướng + mua khi giá sập) | **-8,1 %** | 15,2 % |
| - riêng phần lệnh theo xu hướng | +14,9 % | 5,9 % |
| - riêng phần mua khi giá sập ("dip") | -9,7 % | 12,7 % |
| Thủ công M1 (không mua dip) | **+6,7 %** | 10,0 % |
| Thủ công M2 (một lệnh dip) | -4,1 % | 9,7 % |
| Thủ công M3 / M4 / M5 | khoảng -13 % | 18,2 % |

- Bối cảnh: trong 75 ngày này 5 coin lớn giảm trung bình **41 %** (BTC từ 81.700 xuống 48.000 USDT). BOT lỗ ít hơn hẳn việc giữ coin, nhưng đây **không phải lời giải thích đủ tốt**: ở các đợt giảm tương tự trong 5 năm trước, mô phỏng thường lãi khoảng 9 %, tệ nhất là -5,4 %.
- Phần lỗ đến từ mua dip, nặng nhất ở cú sập ngày 04/12. Theo mức định trước, đây là **cảnh báo**, chưa phải mức dừng hẳn.
- App xếp M5 lên đầu vì thành tích năm trước. Nếu muốn theo tay để thử, hãy dùng **M1 hoặc M2**.

## 3. Kỳ vọng thật
- Mô phỏng 5 năm: 5,4 %/tháng. Cộng thêm giai đoạn mới: khoảng 4,8 %/tháng.
- Lợi nhuận tập trung ở vài quý thị trường tăng mạnh. Nếu chỉ một nửa lợi thế là thật: khoảng **2,2 %/tháng** khi dùng toàn bộ vốn, với 18 % khả năng lỗ sau một năm và 37 % khả năng sụt giảm quá 20 %.
- Dùng 50 % vốn: khoảng 1,1 %/tháng, khả năng sụt giảm quá 20 % chỉ còn 2 %.
- Bỏ hẳn phần dip và dùng toàn bộ vốn cho phần theo xu hướng không tốt hơn: cũng khoảng 1,1 %/tháng nhưng 19 % khả năng sụt giảm quá 20 %. Cách an toàn nhất là giữ nguyên BOT và **giảm vốn**.
- Mục tiêu 5 %/tháng **chưa được chứng minh** trên dữ liệu mới.

## 4. Lỗi nghiêm trọng đã sửa: máy chết khi còn lệnh treo
- Ngày 12/10 có 76 lệnh mua dip đang treo, không kèm cắt lỗ. Phát lại bằng giá thật: tất cả khớp, vị thế gấp 4 lần vốn, **tài khoản mất sạch**.
- Đã sửa: mỗi lệnh vào đều kèm cắt lỗ đặt sẵn trên sàn. Riêng việc này vẫn có thể lỗ khoảng 43 % nếu máy chết nhiều tuần, nên tôi làm thêm "người gác" `scripts/deadman.py`: chạy trên **một thiết bị khác**, tự hủy lệnh vào của bot khi bot im quá 4 giờ (8 giờ nếu chỉ còn lệnh xu hướng), không đụng lệnh bạn tự đặt. Đã thử bằng sàn giả lập và phát lại trên nhật ký tháng 10: không báo nhầm lần nào khi bot khỏe. Chưa thử với sàn Bybit thật.

## 5. Ý tưởng mới đã thử trong đêm (đều không dùng)
- Giảm/tăng phần dip, đổi cách nghiêng theo xu hướng, chỉ đặt lệnh khi giá tới gần: đều kém hơn bản hiện tại.
- Chỉ mua khi giá rơi nhanh: có tín hiệu thật (năm gần nhất 5,15 so với 4,65 %/tháng), nhưng tính cả 5 năm không hơn việc chỉ tăng khối lượng. Theo tiêu chí đặt trước nên không dùng; sẽ chấm lại trên dữ liệu sau 24/12.

## 6. Mốc quyết định cho đợt chạy thử mới (đặt trước, tính từ 24/12)
| Sau | Dừng nếu tổng kết quả dưới | Đi tiếp nếu trên |
|---|---|---|
| 13 tuần (cuối tháng 3) | -7 % | +12 % |
| 26 tuần (cuối tháng 6) | -3,5 % | +17,5 % |

- Ở giữa hai mốc: chạy thử tiếp, chưa dùng tiền thật.
- **Máy tắt không làm mất bằng chứng nữa.** Từ 5/12 đến 23/12 máy bị tắt khoảng 5 lần, có đợt gần 3 ngày, nên chỉ dựa vào bot paper thì không bao giờ đủ 26 tuần liên tục. Hai mốc trên giờ được chấm bằng `scripts/prospective_g2.py`: phát lại đúng luật đã đóng băng trên giá thật cho mọi nến kể từ 24/12, kể cả lúc máy tắt. Công cụ này tái tạo đúng kết quả -8,13 % ở trên. Bot paper vẫn cần chạy để kiểm tra khâu đặt lệnh.
- Xem kết quả: chạy `.venv\Scripts\python.exe scripts\weekly_report.py`, đọc mục "Quyet dinh tien that" ở đầu.
- Nếu lợi thế là thật như mô phỏng, chỉ 5 % khả năng bị dừng oan. Nếu hoàn toàn không có lợi thế, vẫn có 20 % khả năng lọt mốc đi tiếp, nên khi đạt mốc cũng chỉ bắt đầu với vốn nhỏ.
- **Những tuần đầu lệnh dip sẽ rất nhỏ.** Bot tự giảm khối lượng khi tài khoản mô phỏng sụt vốn quá 10 % so với đỉnh 90 ngày; hiện trung bình chỉ còn khoảng 40 % cỡ bình thường, một trong bốn khung gần như ngừng đặt lệnh dip. Phanh sẽ nhả dần từ đầu tháng 1. Trong 5 năm chỉ có 2 lần tương tự; 13 tuần sau đó bot chạy trung bình 77 % cỡ bình thường. Tôi giữ nguyên hai mốc trên: mốc "đi tiếp" vì thế khó đạt hơn một chút, tức là lệch về phía an toàn.
- Kết quả -8,1 % của 75 ngày vừa rồi đã nằm ở vùng "dừng" của bảng này. Vì vậy đợt chạy thử mới là bắt buộc.

## 7. Ý tưởng về nguồn lợi nhuận thứ ba
Tôi thử mua nhóm coin mạnh/bán nhóm coin yếu mỗi tuần trên 77 coin (kể cả coin đã bị hủy niêm yết). Cả ba cách đều không đạt; cách tốt nhất 1,45 %/tháng nhưng có hai năm lỗ.

Trong riêng 5 coin lớn, tôi cũng thử đánh chênh lệch giữa các cặp coin và phòng hộ lệnh dip bằng BTC. Tất cả đều không đạt mức đặt trước; cách tốt nhất lãi 1,16 %/tháng nhưng quá dao động.

## 8. Việc cần bạn quyết định
1. **Cho dịch vụ tự bật lại sau khi máy khởi động.** Đây là nguyên nhân mất hai tháng dữ liệu. Chạy một lần, trong thư mục dự án:
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\register_keepalive.ps1 -Register
```
2. **Trước khi dùng tiền thật cần một máy bật 24/7** (máy nhỏ để riêng hoặc máy chủ thuê). Máy đang dùng bị tắt thường xuyên, không phù hợp để chạy bot thật. Đã có công cụ đóng gói và hướng dẫn chuyển máy: `docs/MAY_24_7_VI.md` (đã thử trong thư mục sạch, chưa thử trên máy khác).
3. Nếu muốn tiến tới tiền thật: tạo khóa **testnet** Bybit rồi tự điền vào `.env` (xem `docs/TESTNET_PLAN_VI.md`), và chuẩn bị một thiết bị thứ hai cho người gác.
4. Khi chạy thật, bắt đầu tối đa 50 % vốn, và chỉ sau khi mốc 26 tuần đạt "đi tiếp".

## 9. Lỗi vận hành khác đã tìm và sửa trong đêm
- Mã trên kho Git **không chạy được ở máy khác**: ba tệp cần thiết bị bỏ sót từ trước, không có cảnh báo. Đã bổ sung và thử lại trong thư mục sạch: tín hiệu trùng khít.
- Bộ chấm mốc 13/26 tuần in ra con số sai (-10,04 thay vì -8,13 %) khi thiếu nến cũ mà không báo lỗi. Giờ nó tự tải đủ nến và từ chối chấm nếu còn lỗ hổng.
- Lệnh đăng ký tự khởi động (mục 8.1) trước đây **bị Windows từ chối nhưng vẫn báo đã tạo**, và phần canh backend dừng khi laptop rút sạc. Đã sửa; lệnh giờ tự đọc lại và báo `OK` hoặc `FAILED`. Nếu bạn từng chạy lệnh này, hãy chạy lại.
- Người gác từng có thể hủy nhầm lệnh xu hướng của một bot đang khỏe. Đã sửa.
- Mất điện đúng lúc bot đang ghi sổ có thể làm hỏng tệp và bot không bật lại được. Giờ tệp cũ luôn còn nguyên cho đến khi tệp mới ghi xong.
- Mỗi bot giữ chỗ 542 MB bộ nhớ dù chỉ cần 61 MB, khiến máy gần cạn. Đã sửa; 11 bot giờ tốn khoảng 1,2 GB thay vì hơn 6 GB.
- Kế hoạch lệnh mỗi 4h giờ xong sau khoảng 3 phút, trước đây gần 9 phút.

Chi tiết và cách tính: `research/diagnostics/oos_20261224/REPORT.md`, `docs/BOT_RUNBOOK_VI.md`.

## 10. Dự đoán giá: làm được gì, không làm được gì (24/12, 08:40)

- **Khoảng giá 1 / 3 / 7 ngày: làm được, đã lên web** (thẻ Manual, bảng "Khoảng giá dự báo"). Khoảng "80 %" chứa giá thật 80 / 84 / 85 % số lần trong năm gần nhất và 80 / 79 / 76 % trong hai tháng
  24/9–23/11. Mỗi dự báo được lưu trước khi biết kết quả và tự chấm; dòng "Tỷ lệ trúng khi chạy thật" sẽ có số từ ngày 25/12. Độ hơn so với cách tính đơn giản (biến động 30 ngày) chỉ 1–2 %.
- **Giá tăng hay giảm: không làm được.** Trên 3 năm, xác suất tăng/giảm rút từ mô hình không hơn tỷ lệ nền ở cả ba tầm. Mô hình kiếm tiền nhờ giữ được các cú đi lớn, không nhờ đoán đúng chiều nhiều hơn 50 %.
  Con số đẹp của 75 ngày trước đó là do may.
- Hai hướng kiếm lời mới cũng trượt và đã đóng: xếp hạng 60 coin thanh khoản nhất bằng học máy (tốt nhất 0,11 %/tháng) và theo xu hướng trên 30 coin (tốt nhất 0,23 %/tháng, sụt 39 %).

**Thử tiếp (09:00)** — ba việc nữa, đều không hơn bản đang chạy nên không đổi gì:

- Huấn luyện thẳng mô hình tăng/giảm trên 415 coin: đoán đúng 50–52 %, xác suất vẫn không hơn tỷ lệ nền.
- Nâng mô hình khoảng giá (thêm BTC, giờ, cuối tuần, khối lượng): chỉ tốt hơn 0,1–0,6 %. Bản đang chạy lấy được khoảng 54 % mức cải thiện tối đa có thể có nếu biết trước độ biến động.
- Dùng dự báo biến động để đặt độ sâu lệnh bắt đáy: 3,3 và 4,2 %/tháng so với 5,6 của G2 trên bốn năm chọn mô hình. Dự báo chính xác hơn mà lời ít hơn.

## 11. Cách đặt lệnh cho người (24/12/2026)
So 5 cách vào và chốt lệnh bằng cùng thước đo, tính cho người chỉ thức 4 trong 6 khung giờ mỗi ngày, cả danh mục đưa về mức sụt vốn 15 %. Lãi mỗi tháng trên 4 năm dùng để chọn:

| Cách | Lãi/tháng | Số lệnh limit/ngày |
|---|---|---|
| Phiếu 4 giờ: Entry 1-2, TP 1-2, cắt lỗ chung | 2,79 % | 40 |
| Cách cũ: hai lệnh rời | 2,60-2,61 % | 40 |
| Phiếu giữ 24 giờ | 2,46 % | 39 |
| Phiếu một lần mỗi ngày | 2,20 % | 9 |
| Chỉ lệnh xu hướng, bỏ bắt đáy | 1,94 % | rất ít |

Trên hai đoạn chưa dùng để chọn, phiếu 4 giờ cũng nhỉnh hơn cách cũ: 4,29 so với 3,99-4,05 (năm gần nhất) và 5,13 so với 4,77-4,83 (09/10-22/12/2026). Trang Manual đã đổi sang phiếu này cho M3, M4, M5. Mức hơn nhỏ, và lệnh bắt đáy lỗ ở mọi cách trong 75 ngày cuối.

**Đính chính cùng ngày:** kết luận ở mục 11 không còn đúng khi thử lại với phần xu hướng và khối lượng thật của M5. Xem mục 12.

## 12. Khối lượng lệnh bắt đáy (24/12/2026)
M5 đặt mỗi lệnh bắt đáy trung bình 27 % vốn, có lúc 73 %. Trong mô phỏng, máy tự bỏ qua lệnh mới khi tổng lỗ có thể vượt 26 % vốn; người đặt sẵn lệnh chờ thì không làm được. Trang Manual nay giảm khối lượng ngay từ lúc đặt để giữ mức đó.

| Cách đặt (cả danh mục ở mức sụt vốn 15 %) | 4 năm để chọn | Năm gần nhất | Lỗ tối đa nếu mọi cắt lỗ cùng chạm |
|---|---|---|---|
| Hai lệnh rời + giới hạn rủi ro (đang dùng) | 3,09 %/tháng | 3,92 %/tháng, sụt vốn 9,4 % | 26 % vốn |
| Hai lệnh rời, không giới hạn | 2,76 % | 2,78 %, 6,2 % | 78 % |
| Phiếu TP 1-2 chung cắt lỗ, không giới hạn | 2,45 % | 2,38 %, 6,6 % | 70 % |

Lưu ý: đây là trung bình của 4 khung giờ. Người dùng chỉ đi theo một khung; khung xấu nhất từng sụt 27 % trong 4 năm đó.

## 13. Bảy nguồn lợi nhuận khác hẳn (24/12/2026)
Thử cạnh nhau, luật chấm ghi trước. Không nguồn nào đạt mức tối thiểu (Sharpe từ 1, ít nhất 75 % số năm có lãi).

| Nguồn | Kết quả sau phí | Vì sao dừng |
|---|---|---|
| Cổ phiếu Mỹ giữ qua đêm | -0,94 %/tháng | hiệu ứng có thật nhưng nhỏ hơn phí |
| Xu hướng trên vàng, dầu, chỉ số | -0,20 %/tháng | không có lời 2014-2023 |
| Lệch giá cuối tuần của hợp đồng cổ phiếu | +13 điểm cơ bản mỗi tuần | chưa khác may rủi |
| Bán khống coin bị hủy niêm yết | +6,5 % mỗi lần | chỉ 23 lần trong 4 năm |
| Bán khống coin vừa niêm yết | +6,1 % mỗi lần | chỉ 24 lần trong 4 năm |
| Lọc lệnh bắt đáy theo lượng tin | không khác biệt | tin nổ ra sau khi giá đã chạy |
| Thu phí funding | +0,23 %/tháng | chỉ 2 trong 4 năm có lãi |

## 14. Vòng hai: bảy phép thử mới (24/12/2026)
| Nguồn | Kết quả sau phí | Kết luận |
|---|---|---|
| Quỹ HLP của Hyperliquid | 2,41 %/tháng, dữ liệu chưa dùng 1,26 % | đạt luật, nhưng bỏ hai đợt tốt nhất thì chỉ còn 0,07 % |
| Chép 10 quỹ Hyperliquid giỏi nhất | -3,47 %/tháng | giỏi trong quá khứ không kéo dài |
| Chênh funding Binance / Bybit | -0,14 %/tháng | phí ăn hết |
| Bán vàng XAU, mua vàng PAXG | +1,04 %/tháng | mới 177 ngày, chưa đủ chắc |
| Bán cả hai chiều ETF đòn bẩy | +0,36 %/tháng | lời dồn vào năm 2020 và 2022 |
| Bắt đáy cổ phiếu khi sàn Mỹ đóng | -0,04 % mỗi lệnh | lỗ |
| Bắt đáy cổ phiếu khi sàn Mỹ mở | -0,13 % mỗi lệnh | lỗ |

## 15. Vòng ba: ít giao dịch, mỗi lệnh lời lớn (24/12/2026)
| Cách | Sharpe ở giai đoạn chọn (cần từ 1) | Kết luận |
|---|---|---|
| Bán khống quỹ biến động UVXY khi thị trường yên | 0,97 | trượt sát mức |
| Mua chỉ số khi đóng cửa gần đáy ngày | 0,46 | trượt |
| Bán khống coin trước ngày mở khóa token | 0,23 | lời chỉ từ một năm |
| Theo cổ phiếu có khoảng trống giá lớn | 0,16 | trượt |
| Mua chỉ số quanh đầu tháng | -0,04 | trượt |
| Mua chỉ số khi RSI 2 ngày thấp | -0,05 | trượt |
| Gộp bốn dòng có lời, đặt cạnh G2 | 1,04 | trượt xác nhận: năm 2024-2025 chỉ 0,17 |

## 16. Nâng chính mô hình dự báo coin (24/12/2026)
Quy tắc mới của chủ dự án: chỉ giao dịch crypto; cổ phiếu, vàng, đô la chỉ làm dữ liệu tham chiếu.

| Mô hình thêm vào (20 %) | Lời mỗi tháng | Năm xấu nhất | Kết luận |
|---|---|---|---|
| Học từ 77 coin | 2,95 % | +0,32 % | mốc so sánh |
| Học từ 670 coin | 2,66 % | -0,20 % | dự báo khớp hơn chút, lời ít hơn |
| 670 coin + giá cổ phiếu, vàng, đô la | 2,58 % | -0,25 % | không giúp |

Đổi hạt giống ngẫu nhiên của cùng một mô hình làm lời lệch từ 2,51 đến 2,95 % dù độ chính xác như nhau. Vì vậy từ nay mỗi so sánh phải chạy ít nhất 12 lần có rung nhẹ rồi lấy trung bình.

## 17. Đo độ nhiễu của G2 và chấm lại hai cách chỉnh cỡ lệnh dip (24/12, buổi trưa)
- Một lần chấm G2 lệch ngẫu nhiên khoảng ±0,12 %/tháng. Vì vậy tôi chấm mỗi phương án 10 lần với cùng bộ nhiễu rồi mới so.
- C2 (chỉnh cỡ lệnh dip theo mô hình dự báo Chronos): hơn G2 0,21 %/tháng ở 4 năm chọn lựa và 0,08 ở năm gần nhất. Giữ làm ứng viên, chỉ chạy giấy.
- D1 (chỉnh theo tỷ trọng biến động giảm): hơn 0,18 ở 4 năm chọn lựa nhưng kém 0,06 ở năm gần nhất. Loại.
- Trong 75 ngày dữ liệu mới, C2 không giúp gì: −8,19 % so với −8,13 % của G2, sụt giảm sâu hơn (16,96 % so với 15,17 %).
- Bảng chấm dữ liệu mới từ 24/12 nay có thêm dòng C2 cạnh G2, tính cả giờ máy tắt.

## 18. Khối lượng theo độ tin cậy (24/12, buổi chiều, theo góp ý của bạn)
- Hệ thống đã làm đúng ý này: mỗi tín hiệu kèm sẵn khối lượng, mạnh thì nhiều, yếu thì ít, quá yếu thì không có lệnh. Nếu vào mọi lệnh cùng cỡ, G2 mất khoảng 1,1 %/tháng.
- Trong mô phỏng 2021–2025 của M5, lệnh xu hướng có tín hiệu mạnh lãi trung bình 4,6 % mỗi lệnh, vừa 2,0 %, yếu 0,2 %. Lệnh yếu chiếm 74 % số lệnh nhưng chỉ 9 % lợi nhuận.
- Nghiêng mạnh hơn nữa về tín hiệu mạnh: tốt hơn 0,66 %/tháng ở 4 năm chọn lựa, nhưng kém 0,73 ở năm gần nhất và lỗ 13,9 % trong 75 ngày mới (G2 lỗ 7,7 %). Loại.
- Bỏ hẳn tín hiệu yếu trên Manual: ít hơn 47 % lệnh xu hướng, lãi gần như giữ nguyên (−0,07 %/tháng), nhưng năm tệ nhất kém hơn 0,25 và sụt giảm sâu hơn 0,8 điểm. Không áp dụng.
- Trang Manual nay ghi độ mạnh cạnh mỗi lệnh và ghi rõ coin nào không vào lệnh vì tín hiệu quá yếu.
- Sửa lỗi bảng chấm dữ liệu mới: trước đây thiếu mô hình chọn cỡ lệnh dip mà bot đang dùng. Sửa xong, 75 ngày mới của G2 là −7,67 % (trước ghi −8,13 %), sụt giảm 15,71 %.
- M5 phụ thuộc nhiều vào khung giờ: khung trên trang đạt 6,0 %/tháng ở 4 năm chọn lựa, ba khung lệch 1–3 giờ chỉ đạt 2,3 / 4,3 / 3,7. Con số của M5 trên trang vì vậy là phía may mắn.

## 19. Bảng điểm giao dịch (24/12, 17:30) — `research/diagnostics/scorecard`
Mô phỏng sau phí và funding bất lợi, chưa phải tiền thật. G2 = bot 4 khung giờ. M5 (nửa cỡ dip) và M1 = đặt tay, trung bình 4 tài khoản, mỗi tài khoản một khung giờ. Sharpe tính từ lãi ngày, quy năm.

| Chỉ số | G2, 5 năm | M5, 5 năm | M1, 5 năm | Giữ BTC, 5 năm | G2, 75 ngày mới | M5, 75 ngày mới | M1, 75 ngày mới | Giữ BTC, 75 ngày mới |
|---|---|---|---|---|---|---|---|---|
| ROI tổng | +2530 % | +523 % | +297 % | +92 % | −7,7 % | +5,3 % | +11,7 % | −41,2 % |
| Lãi/tháng | 5,6 % | 3,0 % | 2,3 % | 1,1 % | −3,2 % | 2,1 % | 4,7 % | −19,4 % |
| DD tối đa | 16,8 % | 19,5 % | 19,4 % | 77,4 % | 15,7 % | 11,3 % | 11,5 % | 51,5 % |
| Sharpe | 2,82 | 1,82 | 1,32 | 0,53 | −1,15 | 1,35 | 2,69 | −3,74 |
| Sortino | 4,48 | 2,88 | 2,15 | 0,78 | −1,26 | 1,77 | 4,00 | −4,33 |
| Calmar | 5,49 | 2,40 | 1,64 | 0,18 | − | − | − | − |
| Profit factor (lệnh) | 1,55 | 1,66 | 1,62 | − | 0,83 | 1,26 | 1,83 | − |
| Tỉ lệ thắng | 65 % | 68 % | 52 % | − | 57 % | 61 % | 66 % | − |

- Số của M1–M5 trên trang nay là trung bình 4 khung giờ. Khung trên trang trước đây là khung may mắn cho cả 5 pipeline; kỳ vọng thật của giao dịch tay khoảng 2,9 %/tháng.
- M5 trên trang dùng nửa cỡ lệnh bắt đáy: lãi tương đương, DD trung bình 18,9 % thay vì 22,9 %.
- 75 ngày mới của M5 được lợi vì phiên ngủ (20:00 UTC) tránh đúng cú sập 4/12. Nếu không bỏ phiên đó, ở khung giờ trên trang M5 nửa cỡ lỗ 1,7 % (cỡ đầy đủ lỗ 14,7 %).

## 20. Ba ý của bạn: một mô hình lớn, dữ liệu, bài test sát thực tế (24/12, tối)
- **Một mô hình lớn: thua.** Lãi/tháng của G2 ở 4 năm chọn lựa: 6 mô hình nhỏ 5,5 %; gộp mọi dữ liệu 4,9 %; đúng một mô hình cây lớn 2,6 %; transformer 4,8 triệu tham số học trên 669 coin 1,4 %. Mô hình gộp đoán thứ hạng nhỉnh hơn nhưng kiếm ít tiền hơn, vì các mô hình nhỏ sai ở những lúc khác nhau.
- **Bài test sát thực tế:** 75 ngày mới trên giá Bybit, đặt trễ 15 phút, khó khớp hơn, cắt lỗ bị trượt giá: G2 −11,0 % (trước báo −7,7 %). Riêng phần xu hướng +14,5 % (trước +14,9 %), riêng phần bắt đáy −12,0 %. Phần xu hướng gần như không phụ thuộc cách khớp lệnh.
- **Dễ dùng hơn:** theo M1 chỉ cần xem trang 2 lần mỗi ngày, cách nhau 12 giờ, lãi gần như không đổi (3,41 so với 3,44 %/tháng ở năm gần nhất; +10,1 % so với +11,7 % trong 75 ngày mới).

## 21. Khi tính đủ khó khăn thực tế, G2 còn bao nhiêu? (24/12, 19:15)
- Mô phỏng lý tưởng: 5,6 %/tháng, DD 17 %. Trên giá Bybit, đặt trễ 15 phút, khó khớp hơn và cắt lỗ trượt giá: **3,8 %/tháng, DD 24 %**. Năm gần nhất 3,7 %/tháng; 75 ngày mới lỗ 11 %.
- Bản giảm nửa cỡ bắt đáy (HD): 3,2 %/tháng, DD 16 %; năm gần nhất 3,4 %/tháng; 75 ngày mới lãi 2,4 %. Trong các tỷ lệ đã thử, đây là bản có DD dưới 20 % với năm tệ nhất cao nhất.
- Chỉ giữ phần xu hướng: rất tốt trong 75 ngày mới nhưng yếu nhất ở 4 năm chọn lựa (1,8–3,0 %/tháng, DD 20–28 %). Không chuyển hẳn sang chỉ vì 75 ngày.
- HD được chấm cạnh G2 trên dữ liệu mới từ 24/12. Nếu sau này dùng tiền thật thì nên bắt đầu với cỡ của HD.

## 22. Bot với độ trễ thật và bản G2 an toàn hơn (24/12, 20:10)
- Bạn đúng: bot không trễ 15 phút. Kế hoạch có sau 2–5 phút từ lúc nến mở, bot đặt lệnh gần như ngay. Từ nay bot được chấm với 5 phút, 15 phút chỉ dành cho đặt tay. Các khó khăn khác giữ nguyên.
- Với độ trễ đúng, G2 đạt 4,0 %/tháng nhưng DD 23 %, vẫn vượt giới hạn 20 %.
- **K12C** (cỡ bắt đáy 1,2 thay vì 1,7, cộng chỉnh theo Chronos): 3,8 %/tháng, DD 16 %. Năm gần nhất 3,7 %/tháng; 75 ngày mới lỗ 5,8 % (G2 lỗ 10,9 %). Đây là ứng viên chính, được chấm cạnh G2 từ 24/12.
- Đặt lệnh bắt đáy sớm từ phút 6 thay vì phút 16: tệ hơn hẳn (DD 34 %). Giữ phút 16.

## 23. Dồn vốn cho mô hình đang đúng, và lãi từ tiền ký quỹ (24/12, 20:20)
- Dồn vốn cho mô hình nhỏ vừa thắng gần đây: chỉ hơn 0,09 %/tháng, trong mức nhiễu. Loại. Kết quả 90 ngày trước không cho biết mô hình nào sắp đúng.
- Tiền ký quỹ nhàn rỗi có thể sinh lãi: Bybit trả khoảng 5–7 %/năm cho stablecoin USDe mà vẫn cho dùng làm ký quỹ. Giả định thận trọng 4 %/năm và để một nửa vốn, K12C tăng từ 3,87 lên 4,04 %/tháng.
- Rủi ro: USDe từng tụt còn khoảng 0,95 trên Bybit trong cú sập 10/10/2025; nếu lặp lại đúng lúc xấu nhất, DD tăng từ 16 % lên khoảng 18 %. Ngoài ra còn rủi ro bên phát hành mất khả năng chi trả, không đo được. Chưa bật gì; đây là lựa chọn khi bắt đầu dùng tiền thật.

## 24. Đính chính: dữ liệu thanh lý và sổ lệnh chưa đủ (24/12, 20:25)
- Trước đó có ghi dữ liệu này thu từ tháng 10 và dùng được từ khoảng 4/1. **Sai.** Máy tắt nhiều tuần, nên mới phủ 165 trên 1.953 giờ, khoảng 8 %.
- Cần khoảng 90 ngày liên tục. Nếu máy chạy không nghỉ từ nay thì sớm nhất là cuối tháng 3/2027. Mỗi ngày máy tắt là một ngày mất hẳn, vì sàn không cho tải lại dữ liệu này.
- Cách chắc chắn nhất là chuyển phần thu dữ liệu sang máy chủ chạy 24/7 (hướng dẫn: `docs/MAY_24_7_VI.md`).

## 25. Ba hướng chạy song song, một hướng thắng rõ: mạng CRASH (24/12, 23:15)
- **CRASH** đọc diễn biến từng phút trong 4 giờ trước khi lệnh bắt đáy khớp, học từ 175.703 lệnh của 77 coin, rồi quyết định vào nửa cỡ, bình thường hay gấp rưỡi.
- Kết quả trong điều kiện thực tế (so với K12C): 4 năm chọn lựa 3,78 → **4,16 %/tháng**, tốt hơn ở cả 4 năm; năm gần nhất 3,65 → 3,84; 75 ngày mới −5,8 % → **−2,9 %**, DD 14,5 → 12,6 %.
- Kiểm tra: đầu vào dựng lại từ dữ liệu cắt trước phút khớp trùng khít; giữ cùng mức vốn mà không chọn lúc thì không hơn; xáo ngày thì không hơn. Vậy đây là khả năng dự đoán thật, không phải do đổi mức vốn.
- Bản ghép tên **K12S**, được chấm trên giá mới từ 24/12. Chỉ bot làm được, vì cỡ lệnh phải tính lại mỗi phút; bot giấy chưa có phần này.
- Hai hướng kia bị loại: lệnh mua bám theo giá từng phút (lỗ 20 bps mỗi lệnh, mọi năm), và mạng đọc dòng lệnh thô cho phần xu hướng (thiếu dữ liệu nhiều năm).

## 26. Phát triển tiếp CRASH (25/12, 0:30)
| Điều kiện thực tế | G2 | K12S (rủi ro thấp hơn) | G2S (cỡ bắt đáy đầy đủ + CRASH) |
|---|---|---|---|
| Lãi/tháng, 4 năm chọn lựa | 4,0 % | 4,2 % | **4,7 %** |
| Năm tệ nhất, lãi/tháng | 1,6 % | 1,8 % | **2,1 %** |
| DD cả quá trình | 23 % | **15 %** | 17,5 % |
| Lãi/tháng, năm gần nhất | 3,8 % | 3,8 % | **4,0 %** |
| 75 ngày mới | −10,9 % | **−2,9 %** | −9,2 % |
- Cả hai đều có DD dưới 20 % và không năm nào lỗ. G2S lãi hơn khi thị trường thuận, K12S chịu cú sập tốt hơn. Cả hai được chấm trên giá mới từ 24/12.
- Cho mạng chọn luôn mức chốt lời: không giúp. Thêm nhiều coin hơn để học: không còn giúp rõ, vì giới hạn là số ngày sập khác nhau chứ không phải số coin.
- **Máy tắt nguồn đột ngột hai lần (23:29 và 23:47)**, nhiều khả năng do quá nóng khi chạy nặng cả ngày. Từ nay việc nặng trên máy chạy qua `scripts/cool_run.py` (một luồng, tự dừng khi nóng) hoặc chuyển lên Kaggle.

## 27. CRASH đã chạy trong bot giấy (25/12, 0:40)
- Dịch vụ `scripts/crash_shadow.py` tính lại cỡ của cả 100 lệnh bắt đáy mỗi phút; bot giấy mới `paper_k12s` đọc và sửa lệnh đang chờ trong vòng 25 giây.
- Chốt an toàn: nếu dữ liệu cũ quá 3 phút, thiếu hoặc hỏng thì bot dùng cỡ bình thường.
- Test dựng lại các lệnh cũ bằng mã chạy thật và ra đúng đầu vào của bản nghiên cứu.
- Hai thứ này được `scripts\restart_all.ps1` bật cùng các bot khác. Máy khởi động lại thì phải chạy lại lệnh đó.

## 28. Sửa bot k12s, và thử mạng "giữ hay thoát" (25/12, 1:40)
- Giới hạn an toàn đặt lúc 0:34 (CRASH chỉ can thiệp khi giá đã gần) làm mất hơn một phần ba lợi ích. Đã bỏ từ 0:48: bot nay áp dụng cho mọi lệnh như bản nghiên cứu, và chỉ thay cách tính hạn mức rủi ro.
- Mạng quyết định giữ hay thoát sớm lệnh bắt đáy: 4,0 so với 4,2 %/tháng. Loại, giữ luật cũ.

## 29. Toàn bộ hệ thống cộng lại, điều kiện thực tế (25/12, 1:45)
| Lãi/tháng | 2021 | 2022 | 2023 | 2024 | 2025 (năm gần nhất) | 5 năm | DD |
|---|---|---|---|---|---|---|---|
| G2 + carry (bản cũ) | 1,9 % | 1,8 % | 3,9 % | 10,0 % | 3,9 % | 4,2 % | 21 % |
| **K12S + carry** (rủi ro thấp) | 2,0 % | 2,8 % | 4,2 % | 8,8 % | 3,9 % | 4,3 % | **15 %** |
| **G2S + carry** (lãi cao) | 2,2 % | 3,0 % | 4,3 % | 10,6 % | 4,0 % | **4,8 %** | 17 % |
- G2S + carry đạt 5,0 %/tháng ở 4 năm chọn lựa, không năm nào lỗ, DD dưới 20 %. Mục tiêu cũng đòi 5 % ở năm gần nhất: mới đạt 4,0 %.
- Trung bình được kéo lên bởi năm 2024. Đa số các năm khác chỉ 2–4 %/tháng.
- 75 ngày mới vẫn lỗ (chưa tính carry): K12S −2,9 %, G2S −9,2 %. Vì vậy khả năng thật thấp hơn số trong bảng.

## 30. Đính chính con số của CRASH, và thử học thêm cú sập 2017–2019 (25/12, 3:25)
- Huấn luyện lại CRASH từ đầu với hạt giống ngẫu nhiên khác: vẫn tốt hơn K12C ở cả 4 năm và ở năm gần nhất, nhưng lợi ích ở 4 năm chọn lựa chỉ +0,21 %/tháng thay vì +0,39. Con số báo trước đây có phần may mắn.
- Con số dùng từ nay là trung bình hai lần huấn luyện:

| Lãi/tháng, điều kiện thực tế | 4 năm chọn lựa | Năm gần nhất | 5 năm | DD |
|---|---|---|---|---|
| K12S + carry | 4,3 % (trước ghi 4,4) | 3,9 % | 4,2 % | 15 % |
| G2S + carry | 4,9 % (trước ghi 5,0) | 4,0 % | 4,7 % | 18 % |

- Học thêm 505 ngày có cú sập từ 2017–2019: đoán khá hơn cho năm 2021 nhưng không ra thêm tiền. Loại.

## 31. Phần xu hướng có phải may mắn không? Không (25/12, 5:35)
- Sáu mô hình của phần xu hướng luôn dùng một hạt giống ngẫu nhiên. Đã huấn luyện lại tất cả với 5 hạt giống khác, trên Kaggle.
- Lãi/tháng của K12S (điều kiện thực tế, chưa có carry): 4 năm chọn lựa 4,16 % với bản đang dùng, trung bình 4,10 % với 5 bản mới (3,9–4,3). Năm gần nhất 3,84 % so với 3,89 % (3,8–4,1). Không bản nào có năm lỗ, DD cao nhất 17 %.
- Lấy trung bình dự báo của 5 bản: 3,99 %, không tốt hơn. Loại.
- Kỳ vọng trung thực của K12S sau khi trừ mọi phần may mắn khi huấn luyện: khoảng 4,0 %/tháng ở 4 năm chọn lựa, 3,9 % ở năm gần nhất.

## 32. Hai loại lệnh mới do mạng chọn: cả hai bị loại (25/12, 7:35)
- **Bán khống khi giá vọt mạnh:** các lệnh mạng chọn vẫn lỗ ở 3 trong 4 năm. Giá vọt lên thường đi tiếp, khác hẳn cú sập (người bán bị ép bán rồi sẽ hết hàng để bán).
- **Bắt đáy nông (2 sigma):** mạng chọn đúng hướng (lệnh được chọn tốt hơn lệnh bị bỏ ở mọi năm), nhưng 2021 và 2022 chỉ hòa vốn, không đạt quy tắc đặt trước.
- Mỗi mạng được huấn luyện hai lần độc lập và cho cùng kết luận.

## 33. Thêm dấu hiệu "bị ép bán" cho CRASH: không giúp (25/12, 9:15)
- Dấu hiệu dùng: giá hợp đồng tụt dưới giá giao ngay từng phút trước lệnh khớp, của 77 coin.
- Dấu hiệu này có thật, nhưng CRASH đã suy ra được nó từ giá và khối lượng. Hai lần huấn luyện độc lập: 4,08 %/tháng, bằng đúng bản hiện tại.

## 34. Sàng mọi nguồn dữ liệu còn lại cho phần bắt đáy: không còn gì mới (25/12, 10:20)
- 17 thước đo từ mọi nguồn khác trong kho (số hợp đồng đang mở, cỡ lệnh, giao ngay, OKX, sổ lệnh, biến động ngụ ý, vay ký quỹ) được so với phần CRASH đoán sai.
- Chỉ một thước đo qua vòng sàng: mức biến động ngụ ý của quyền chọn BTC. Huấn luyện hai lần với nó: 4,00 so với 4,08 %/tháng. Loại.
- Kết luận: kho dữ liệu hiện có không còn gì thêm cho phần bắt đáy. Chỉ còn chờ dữ liệu thanh lý và sổ lệnh đang thu trực tiếp.

## 35. Làm chuyên cho Bybit (25/12, 10:50)
- Từ nay mọi bản mới đều chấm trên giá Bybit với độ trễ và trượt giá thật của bot. Dữ liệu Binance chỉ dùng làm đầu vào.
- Trước 9/2024, chạy trên Bybit kém hơn trên giá Binance khoảng 0,4 %/tháng. Nguyên nhân: đôi khi Bybit chỉ thiếu một chút là chạm chốt lời, rồi giá quay đầu.
- Năm gần nhất, với K12S và G2S, phần kém này chỉ còn 0,0–0,1 %/tháng. Các con số đang báo đều đã là số trên Bybit.
- Đã thử luật "thoát ngay khi Binance chạm chốt lời mà Bybit chưa": lãi giảm 0,05–0,14 %/tháng. Loại, vì lệnh Bybit thường tự khớp vài phút sau với phí rẻ hơn.

## 36. K12S đã có trên tab Bot (25/12, 10:55)
- Khung "Bản tốt nhất hiện nay: K12S" gồm: vốn và lệnh đang giữ của bot giấy, mạng CRASH đang tăng/giảm cỡ bao nhiêu lệnh, điểm trên giá mới, và bảng số thực tế trên Bybit của K12S, G2S, G2.
- Khung tự cập nhật mỗi phút và báo đỏ nếu bot hoặc CRASH ngừng chạy. Chỉ tài khoản có quyền xem tab Bot mới thấy.

## 37. Tăng quy mô để đạt 5 %/tháng? Không được trong giới hạn DD 20 % (25/12, 11:10)
| Quy mô K12S | Lãi/tháng, 4 năm chọn lựa | DD | Năm tệ nhất |
|---|---|---|---|
| ×1,00 (đang chạy) | 4,1 % | 15 % | 1,7 % |
| ×1,15 | 4,4 % | 18 % | 1,8 % |
| ×1,30 | 4,7 % | 20,5 % | 1,9 % |
| ×1,45 | 5,1 % | **23 %** | 2,0 % |
- Quy mô tăng 45 % chỉ đổi được thêm 25 % lãi nhưng DD tăng 50 %. Phần lãi thêm gần như chỉ đến ở năm 2024.
- Muốn lãi cao hơn thì G2S (4,65 %, DD 18 %) là cách tốt hơn so với phóng to cả hệ thống.

## 38. Thêm nguồn cho năm yếu: đánh cặp giữa 5 coin lớn. Bị loại bởi dữ liệu sạch (25/12, 11:10)
- Ý tưởng: mua coin đang mạnh lên, bán coin đang yếu đi. Gắn vào K12S ở cỡ nhỏ, 4 năm chọn lựa tăng 0,34 %/tháng, cả 4 năm đều tốt hơn, DD còn giảm.
- Nhưng ở năm gần nhất, chưa ai từng xem, nguồn này lỗ 1,7 %/tháng; 75 ngày mới lỗ 1,4 %/tháng. Loại hẳn.
- Bài học: 4 năm đẹp trên chính dữ liệu đã sinh ra ý tưởng thì không chứng minh được gì.

## 39. Thoát lệnh sớm khi thị trường quay ngược (ý của chủ tài khoản, 25/12, 12:30)
- Đúng: 85 % lệnh xu hướng, và 90 % lệnh vào mù, có lúc lãi trước khi đóng.
- Nhưng vào mù rồi chốt lời nhỏ vẫn lỗ: thắng 86 % số lệnh mà trung bình vẫn âm, vì vài lệnh lỗ lớn ăn hết các khoản lãi nhỏ.
- Khi thị trường quay ngược với lệnh đang giữ, giữ tiếp trung bình vẫn có lãi. Luật thoát sớm (có nghỉ 1 ngày để tránh vào ra liên tục) làm lãi giảm 0,28 %/tháng, nặng nhất ở 2021 và 2022.
- Hai luật thoát khi dự báo yếu đi: không khác biệt.
- Chỉ ba luật viết tay này bị loại. Hướng để một mạng tự học cách vào và thoát lệnh vẫn mở, đang làm (`trader`).

## 40. Bắt đáy khung 2 giờ và 8 giờ (25/12, 12:30)
- Khung 2 giờ: loại, lợi thế quá nhỏ.
- Khung 8 giờ: từng lệnh rất tốt (có lãi cả 4 năm), nhưng ghép vào K12S thì thêm 0,40 %/tháng mà DD tăng từ 15 lên 19 %. Chỉ thêm lệnh khung 4 giờ còn được 0,56 %. Loại.

## 41. Bớt luật viết tay ở phần xu hướng (25/12, 13:15)
- Phát hiện: để cỡ lệnh bám sát dự báo của model, thay vì "mỗi ngày chỉnh một lần, lệch 40 % mới chỉnh", thì 2021–2025 tăng 0,36 %/tháng, năm gần nhất tăng 3,84 → 4,23 %/tháng, kể cả khi phí gấp đôi cũng vẫn hơn.
- Nhưng 75 ngày mới phần xu hướng kém 1,7 điểm, quá mức 1 điểm đã đặt trước. Chưa đưa vào K12S; được chấm trên giá mới bên cạnh K12S (tên K12SF).

## 42. Rà lại các hướng từng bị loại (25/12, 13:00)
- 274 mục đã đóng, chỉ khoảng 28 mục từng dùng model học. Năm hướng được mở lại, xếp theo ưu tiên trong `docs/REOPENED_DIRECTIONS.md`.
- Hướng số 1 đang chạy: mạng tự học cách vào, giữ, giảm và thoát lệnh xu hướng, học từ 77 coin.

## 43. Mạng tự vào ra lệnh, bản đầu tiên: chưa đạt (25/12, 13:45)
- Lãi 3,5–3,9 %/tháng, kém K12S (4,16 %).
- Lý do: trước 2021 không có tín hiệu thật để học, nên mạng phải học từ tín hiệu thay thế trên 77 coin và học sai thói quen. Năm 2023 và 2024, khi đã có 1–2 năm tín hiệu thật, lãi trên mỗi đơn vị rủi ro có tăng.
- Hướng vẫn mở. Bản sau sẽ học từ dự báo thật cho nhiều coin.

## 44. Mạng học chung ba khung giờ thay CRASH: không hơn (+0,08 %/tháng). Giữ CRASH.

## 45. Ba model học thay cho luật viết tay (25/12, 15:30). Chưa bản nào được đưa vào bot
- **Học chung mọi trạng thái thị trường** (quyền chọn, funding, vị thế mở, tâm lý, độ rộng, BTC): 2021–2025 đạt 5,30 và 5,19 %/tháng (F20: 4,52 %), tốt hơn cả 4 năm, không thấy rò rỉ. Nhưng năm gần nhất chỉ 3,83 và 3,97 % (F20: 4,23 %). Trượt điều kiện đã ghi trước.
- **Mạng tự vào ra lệnh, bản hai:** sửa được năm 2021 nhưng chỉ hơn F20 0,02–0,10 %/tháng.
- **Mạng tự chọn chỗ đặt lệnh bắt đáy:** có lãi mọi năm nhưng quá mỏng để phân biệt với may rủi.

## 46. Model trạng thái thị trường trên dữ liệu mới (25/12, 15:55)
- Đã dựng nguồn dữ liệu trực tiếp và kiểm tra khớp với kho nghiên cứu.
- 75 ngày mới, phần xu hướng: luật cũ +14,5 %, bớt luật (F20) +12,8 %, thêm model +11,1 %. Kém ở cả hai giai đoạn chưa từng thấy, nên không dùng; chỉ giữ một dòng đối chứng (K12SM) trong bảng chấm hằng ngày.
- Bài học: đẹp trên 2021–2025, kể cả khi không rò rỉ, vẫn chưa đủ. Dữ liệu mới mới là trọng tài.

## 47. Chấm từng luật tay trên 35 coin lạ (25/12, 16:20)
- F20 (bớt luật chỉnh cỡ) không giúp gì trên coin lạ: bỏ hẳn.
- Luật có ích rõ nhất: chờ giá vào tốt hơn một chút (0,25 lần dao động 4 giờ). Vào ngay mất 0,27 %/tháng; chờ sâu hơn cũng kém.
- Chốt lời cố định, dời hoà vốn, độ rộng cắt lỗ: gần như không ảnh hưởng tới lãi. Lãi đến từ dự báo, không phải từ các luật này.
- Nới lỏng cắt lỗ và bỏ dời hoà vốn: +0,23 %/tháng trên coin lạ nhưng −0,41 % và DD tăng 3,7 điểm ở năm gần nhất của 5 coin lớn. Chưa nhận, chỉ chấm trên giá mới (K12SL).
- Đổi một luật nhỏ cũng làm một năm của 5 coin lệch ±0,4 %/tháng, nên từ nay ưu tiên chấm trên nhiều coin.

## 48. CRASH trên 72 coin khác (25/12, 17:16): được ủng hộ, chưa được xác nhận trọn vẹn
- Lợi thế trên 72 coin ngang với 5 coin lớn (+0,039 so với +0,037 lần dao động mỗi lệnh); 97 % số coin được lợi; năm gần nhất cũng dương.
- Nhưng năm 2024 thì âm và độ tin cậy là 2,8, trong khi điều kiện đặt trước là dương cả 5 năm và từ 3 trở lên.
- K12S vẫn là ứng viên số một. Ở năm gần nhất, lợi ích của CRASH trên 5 coin lớn gần như bằng không, nên giá mới sẽ quyết định.

## 49. Chốt lời, cắt lỗ của lệnh bắt đáy trên 72 coin lạ (25/12, 17:40)
- Chốt lời sớm hơn và cắt lỗ chặt hơn đều làm mất tiền, trên cả 72 coin lạ lẫn 5 coin lớn.
- Cắt lỗ đang dùng (4 lần dao động) hơi chặt: nới lên 6 tốt hơn ở cả 5 năm. Nhưng trong tài khoản chỉ thêm 0,02–0,10 %/tháng và 75 ngày mới kém 0,5 điểm, nên chưa đổi; chấm tiếp trên giá mới (K12S6).
- Cảnh báo: thang bắt đáy đơn thuần gần như không có lợi thế trên coin khác. Lợi thế trên 5 coin lớn có thể nhỏ hơn số liệu cũ cho thấy.

## 50. Giảm tỷ trọng bắt đáy? Không nên (25/12, 17:46)
- Chuyển một phần ba vốn bắt đáy sang xu hướng: lãi 4,16 → 3,96 %/tháng, DD toàn kỳ 15,0 → 20,6 %. Bỏ hẳn bắt đáy: 2,88 %/tháng, DD 23,6 %.
- Lệnh bắt đáy kiếm tiền vào lúc phần xu hướng đứng yên, nên bỏ bớt làm các đợt sụt vốn sâu hơn. Giữ nguyên tỷ trọng của K12S.
