# ClusterLab – Hệ thống nghiên cứu & đối sánh thuật toán phân cụm

Ứng dụng web và bộ công cụ thực nghiệm hỗ trợ **nghiên cứu, đánh giá và đối sánh các thuật toán phân cụm**: **IP-DCA** (Improved Proximal Difference-of-Convex Algorithm), **K-Means**, **MW-K-Means** và **GK-RDCA**.

Hệ thống cho phép thực hiện toàn bộ quy trình thực nghiệm trên một giao diện thống nhất: quản lý dữ liệu và bộ dữ liệu chuẩn (benchmark), tiền xử lý, chạy thực nghiệm theo dõi tiến độ nền, đối sánh mô hình, phân tích độ nhạy và quản lý artifact kết quả.

---

## Tính năng chính

| Nhóm | Chức năng |
|---|---|
| **Overview** | **Research Hub** (`/`) – tổng quan không gian nghiên cứu và trạng thái thực nghiệm |
| **Data Pipeline** | **Datasets & Benchmarks** (`/datasets`) – tải lên CSV, nhập dữ liệu từ URL, nạp bộ dữ liệu chuẩn (`Iris`, `Wine`, `Breast Cancer`, `Yeast`), xem trước, kiểm tra và thống kê đặc trưng<br>**Preprocessing** (`/preprocessing`) – cấu hình, chạy tiền xử lý và xem trước dữ liệu sau xử lý |
| **Core Algorithms** | **Algorithm Docs** (`/algorithms`) – tài liệu toán học, hàm mục tiêu, quy trình cập nhật và tham số cho IP-DCA, K-Means, MW-K-Means, GK-RDCA<br>**Experiments** (`/experiments`) – chạy thực nghiệm (hỗ trợ chạy nền, theo dõi tiến độ và hủy), xem quá trình hội tụ, trọng số đặc trưng, khởi tạo, log thực thi và xuất kết quả |
| **Research & Benchmarks** | **Model Comparison** (`/comparison`) – đối sánh trực tiếp các thuật toán và chạy bộ benchmark<br>**Evaluation** (`/evaluation`) – đánh giá chất lượng phân cụm (Silhouette, các chỉ số khi có nhãn, v.v.)<br>**Sensitivity & Stability** (`/sensitivity`) – phân tích độ nhạy tham số, tính ổn định và biểu đồ |
| **Outputs** | **Artifacts** (`/artifacts`) – quản lý, xem chi tiết và tải xuống các tệp kết quả sinh ra từ thực nghiệm |

Ngoài giao diện web, thư mục [`Clustering-Algorithm/`](./Clustering-Algorithm/README.md) cung cấp bộ script Python độc lập để chạy benchmark trực tiếp từ dòng lệnh.

---

## Công nghệ

- **Backend (`backend_dacn`):** Python 3.12, FastAPI, SQLAlchemy, Alembic, PyMySQL, Pydantic v2, NumPy, pandas, SciPy, scikit-learn, matplotlib, seaborn, openpyxl, joblib, tabulate
- **Frontend (`frontend_dacn`):** Next.js 16, React 19, TypeScript 5, Tailwind CSS v4, TanStack Query, Zustand, React Hook Form, Zod, Axios, Recharts, Lucide React
- **Cơ sở dữ liệu:** MySQL 8

---

## Cấu trúc thư mục

```text
dacn/
├── backend_dacn/            # FastAPI backend
│   ├── app/
│   │   ├── algorithms/      # Cài đặt IP-DCA, K-Means, MW-K-Means, GK-RDCA & benchmark
│   │   ├── core/            # Cấu hình, database, exceptions
│   │   ├── modules/         # Router, service, model theo từng module chức năng
│   │   ├── shared/          # Tiện ích dùng chung
│   │   ├── storage/         # Quản lý lưu trữ file
│   │   └── main.py          # Entry point FastAPI
│   ├── migrations/          # Alembic database migrations
│   ├── storage/             # Dữ liệu tải lên, kết quả, exports, comparisons...
│   ├── tests/               # Unit & integration tests (pytest)
│   └── requirements.txt
├── frontend_dacn/           # Next.js frontend (ClusterLab)
│   ├── src/
│   │   ├── app/             # App Router pages: /datasets, /preprocessing, /algorithms, ...
│   │   ├── components/      # Layout & UI components
│   │   ├── constants/       # Navigation & cấu hình tĩnh
│   │   ├── features/        # Các module tính năng frontend
│   │   ├── hooks/           # Custom hooks
│   │   ├── lib/api/         # Axios client, endpoints, TanStack Query keys
│   │   ├── stores/          # Zustand stores
│   │   └── types/           # TypeScript types
│   └── package.json
├── Clustering-Algorithm/    # Script đánh giá & benchmark độc lập (CLI)
│   ├── data/                # Dữ liệu mẫu (vd: bankVN80k.csv)
│   ├── model/               # Thuật toán (dca.py, gk_rdca.py, kmeans.py, mw_kmeans.py)
│   ├── results/             # Kết quả CSV & biểu đồ PNG
│   └── README.md
└── specification/           # Tài liệu đặc tả hệ thống
    ├── SYSTEM_ARCHITECTURE.md
    ├── DB_SCHEMA.md
    ├── USECASE.md
    └── contracts/
        ├── API_CONTRACT.md
        └── SERVICE_CONTRACT.md
```

---

## Yêu cầu môi trường

- Python 3.12
- Node.js 20 LTS trở lên và npm
- MySQL 8

---

## 1. Chạy Backend (`backend_dacn`)

### 1.1. Tạo môi trường ảo và cài thư viện

```bash
cd backend_dacn
python -m venv .venv

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# Linux / macOS
source .venv/bin/activate

pip install -r requirements.txt
```

### 1.2. Cấu hình file `.env`

Tạo file `backend_dacn/.env` (tham khảo `backend_dacn/.env.example`):

```env
APP_NAME="IP-DCA System"
APP_ENV=development
DEBUG=true
API_PREFIX=/api/ip-dca

DATABASE_URL=mysql+pymysql://root:mat_khau@localhost:3306/dacn?charset=utf8mb4

STORAGE_ROOT=./storage
MAX_UPLOAD_SIZE_MB=100
```

Tạo database trong MySQL trước khi chạy migration:

```sql
CREATE DATABASE dacn CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 1.3. Chạy migration

```bash
alembic upgrade head
```

### 1.4. Khởi động server

```bash
uvicorn app.main:app --reload --port 8000
```

Kiểm tra nhanh trên trình duyệt:

- Health check: <http://localhost:8000/health>
- Swagger UI: <http://localhost:8000/docs>

Chạy kiểm thử backend:

```bash
pytest
```

---

## 2. Chạy Frontend (`frontend_dacn`)

```bash
cd frontend_dacn
npm install
```

Tạo file `frontend_dacn/.env.local` (có thể bỏ qua nếu backend chạy tại `localhost:8000`, vì đây là giá trị mặc định trong `src/lib/api/axios.ts`):

```env
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/ip-dca
```

Khởi động ứng dụng:

```bash
npm run dev
```

Mở trình duyệt tại **<http://localhost:3000>**.

> Backend hiện chỉ cho phép CORS từ `http://localhost:3000` và `http://127.0.0.1:3000`. Nếu đổi cổng frontend, hãy cập nhật `allow_origins` trong `backend_dacn/app/main.py`.

---

## 3. Chạy script benchmark độc lập (`Clustering-Algorithm`)

Xem chi tiết tại [`Clustering-Algorithm/README.md`](./Clustering-Algorithm/README.md).

```bash
cd Clustering-Algorithm
pip install -r requirements.txt

# Chạy toàn bộ 4 thuật toán trên các dataset chuẩn
python evaluate_all_models.py

# Hoặc chạy từng thuật toán riêng lẻ
python evaluate_classic_kmeans.py
python evaluate_mw_kmeans.py
python evaluate_dca.py
python evaluate_gk_rdca.py

# Đánh giá trên file CSV tùy chỉnh
python evaluate_gk_rdca.py --dataset-file data/bankVN80k.csv --target-column cluster_group
```

Kết quả mặc định được lưu tại `Clustering-Algorithm/results/all_models_results.csv` và `all_models_results.png`.

---

## 4. Hướng dẫn sử dụng nhanh

1. Vào **Datasets & Benchmarks** để tải lên file **CSV**, nhập từ URL hoặc nạp bộ dữ liệu chuẩn (`Iris`, `Wine`, `Breast Cancer`, `Yeast`).
2. Xem trước dữ liệu, chạy kiểm tra hợp lệ (validate) và kiểm tra đặc trưng của dataset.
3. Vào **Preprocessing** để cấu hình và chạy quy trình tiền xử lý.
4. Tham khảo **Algorithm Docs** để xem công thức toán học và tham số của từng thuật toán.
5. Vào **Experiments** để chạy thực nghiệm và theo dõi tiến độ, log, quá trình hội tụ và trọng số đặc trưng.
6. Sử dụng **Model Comparison**, **Evaluation** và **Sensitivity & Stability** để đối sánh thuật toán và phân tích độ nhạy.
7. Truy cập **Artifacts** để quản lý và tải xuống các tệp kết quả đã xuất.

---

## 5. Tài liệu thiết kế

- [System Architecture](./specification/SYSTEM_ARCHITECTURE.md)
- [Database Schema](./specification/DB_SCHEMA.md)
- [Use Cases](./specification/USECASE.md)
- [API Contract](./specification/contracts/API_CONTRACT.md)
- [Service Contract](./specification/contracts/SERVICE_CONTRACT.md)

---

## 6. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Backend báo lỗi thiếu `DATABASE_URL` | Chưa tạo `backend_dacn/.env` hoặc chưa khai báo biến `DATABASE_URL`. |
| Không kết nối được MySQL | MySQL chưa chạy, sai thông tin đăng nhập hoặc chưa tạo database (`dacn`). |
| Lỗi bảng không tồn tại | Chưa chạy `alembic upgrade head` trong thư mục `backend_dacn`. |
| Frontend không kết nối được API | Backend chưa chạy ở cổng `8000` hoặc `NEXT_PUBLIC_API_BASE_URL` sai. |
| Lỗi CORS | Frontend không chạy ở `http://localhost:3000` hoặc `http://127.0.0.1:3000`. |
| Upload bị từ chối | Định dạng file không hợp lệ hoặc vượt quá `MAX_UPLOAD_SIZE_MB` (mặc định `100` MB). |

---

## Tài liệu tham khảo nghiên cứu

- **IP-DCA, GK-DCA, GK-RDCA:** Le Thi Hoai An, Le Hoai Minh, and Pham Dinh Tao, *"New and efficient DCA based algorithms for minimum sum-of-squares clustering,"* Pattern Recognition 47 (2014), 388–401, [doi:10.1016/j.patcog.2013.07.012](https://doi.org/10.1016/j.patcog.2013.07.012).
- **MSSC by DC Programming and DCA:** Le Thi Hoai An and Pham Dinh Tao, *"Minimum Sum-of-Squares Clustering by DC Programming and DCA,"* ICIC 2009, LNAI 5755, 327–340.
- **MW-K-Means:** YanPing Zhao and XiaoLai Zhou, *"K-means Clustering Algorithm and Its Improvement Research,"* Journal of Physics: Conference Series 1873 (2021), 012074, [doi:10.1088/1742-6596/1873/1/012074](https://doi.org/10.1088/1742-6596/1873/1/012074).
