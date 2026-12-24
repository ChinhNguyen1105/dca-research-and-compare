# ClusterLab (`frontend_dacn`)

Giao diện web tổng quát cho **Đồ án chuyên ngành** — hỗ trợ phân cụm, so sánh, đánh giá, trực quan hóa và phân tích dữ liệu dạng bảng (CSV) trên mọi lĩnh vực (không giới hạn trong dữ liệu ngân hàng).

## Tính năng chính
- **Datasets**: Tải lên dữ liệu CSV, xem trước, kiểm tra chất lượng và cấu hình nhãn tham chiếu.
- **Preprocessing**: Xử lý giá trị thiếu/ngoại lai, mã hóa và chuẩn hóa dữ liệu.
- **Algorithms**: Tài liệu toán học và tham số của `IP-DCA`, `K-Means`, `MW-K-Means`, `GK-RDCA`.
- **Experiments**: Chạy thực nghiệm phân cụm đa khởi tạo (`K-Means++` / `VNS`) và theo dõi tiến độ.
- **Evaluation & Visualization**: Đánh giá `Silhouette`, `Davies-Bouldin`, `Soft/Hard MSSC`, `ARI`; trực quan hóa phân bố cụm và tâm cụm.
- **Comparison & Sensitivity**: So sánh `IP-DCA`, `K-Means`, `MW-K-Means`, `GK-RDCA`; phân tích độ nhạy tham số.
- **Cluster Analysis, Artifacts & Privacy**: Hồ sơ thống kê cụm, diễn giải đặc trưng, quản lý artifact và ẩn danh hóa dữ liệu nhạy cảm.

## Cài đặt & chạy

```bash
cd frontend_dacn
npm install
npm run dev
```

Mặc định kết nối backend tại `http://localhost:8000/api/ip-dca` (cấu hình trong `.env.local`).
