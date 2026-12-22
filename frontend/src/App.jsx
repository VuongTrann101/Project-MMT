import React, { useEffect, useRef, useState } from "react";
import {
  detectImage,
  detectVideo,
  fetchHealth,
  getApiModeLabel,
  resolveApiUrl,
} from "./api.js";

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function App() {
  const [activeTab, setActiveTab] = useState("image");
  const [health, setHealth] = useState({ state: "loading", data: null, error: null });

  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState("");
  const [confidence, setConfidence] = useState(0.25);
  const [isDragging, setIsDragging] = useState(false);

  const [isLoading, setIsLoading] = useState(false);
  const [elapsedSec, setElapsedSec] = useState(0);
  const [errorMsg, setErrorMsg] = useState(null);

  const [imageResult, setImageResult] = useState(null);
  const [videoResult, setVideoResult] = useState(null);

  const fileInputRef = useRef(null);

  const loadHealth = async () => {
    setHealth((prev) => ({ ...prev, state: "loading", error: null }));
    try {
      const data = await fetchHealth();
      setHealth({ state: "ok", data, error: null });
      if (data?.limits?.default_confidence) {
        setConfidence(data.limits.default_confidence);
      }
    } catch (err) {
      setHealth({
        state: "error",
        data: null,
        error: err.message || "Không thể kết nối backend",
      });
    }
  };

  useEffect(() => {
    loadHealth();
  }, []);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  useEffect(() => {
    if (!isLoading) {
      setElapsedSec(0);
      return undefined;
    }
    const started = Date.now();
    const timer = setInterval(() => {
      setElapsedSec(((Date.now() - started) / 1000).toFixed(1));
    }, 100);
    return () => clearInterval(timer);
  }, [isLoading]);

  const resetSelection = () => {
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(null);
    setPreviewUrl("");
    setErrorMsg(null);
    setImageResult(null);
    setVideoResult(null);
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  const handleTabChange = (tab) => {
    if (tab === activeTab) return;
    setActiveTab(tab);
    resetSelection();
  };

  const handleFileSelected = (file) => {
    if (!file) return;
    if (previewUrl) URL.revokeObjectURL(previewUrl);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
    setErrorMsg(null);
    setImageResult(null);
    setVideoResult(null);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) handleFileSelected(file);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setErrorMsg("Vui lòng chọn một file trước khi gửi yêu cầu nhận diện.");
      return;
    }

    setIsLoading(true);
    setErrorMsg(null);
    setImageResult(null);
    setVideoResult(null);

    try {
      if (activeTab === "image") {
        const res = await detectImage(selectedFile, confidence);
        setImageResult(res);
      } else {
        const res = await detectVideo(selectedFile, confidence);
        setVideoResult(res);
      }
    } catch (err) {
      const prefix = err.status ? `Lỗi HTTP ${err.status}: ` : "Lỗi kết nối mạng / CORS: ";
      setErrorMsg(`${prefix}${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  const limits = health.data?.limits || {
    max_image_size_mb: 5,
    max_video_size_mb: 10,
    max_video_duration_sec: 10,
    max_video_dim: 640,
  };

  return (
    <div className="page">
      <header className="topbar">
        <div className="brand">
          <span className="brand-badge">MMT</span>
          <div>
            <h1>YOLO Object Detection</h1>
            <p className="subtitle">
              Ứng dụng web phát hiện đối tượng — Từ Code đến Cloud (FastAPI + Ultralytics YOLO)
            </p>
          </div>
        </div>

        <div className="health-box">
          <span className={`status-pill status-${health.state}`}>
            <span className="status-dot" />
            {health.state === "ok" && `Backend OK · ${health.data?.model}`}
            {health.state === "loading" && "Đang kiểm tra /health..."}
            {health.state === "error" && "Backend chưa phản hồi"}
          </span>
          <button
            type="button"
            className="btn-ghost"
            onClick={loadHealth}
            title="Kiểm tra lại GET /health"
          >
            Kiểm tra lại
          </button>
        </div>
      </header>

      <section className="info-strip">
        <div>
          <span className="label">Endpoint API:</span>{" "}
          <code>{getApiModeLabel()}</code>
        </div>
        <div>
          <span className="label">Giới hạn Ảnh:</span> JPG/PNG ≤ {limits.max_image_size_mb} MB
        </div>
        <div>
          <span className="label">Giới hạn Video:</span> MP4 ≤ {limits.max_video_size_mb} MB · ≤{" "}
          {limits.max_video_duration_sec}s · tối đa {limits.max_video_dim}px
        </div>
      </section>

      <main className="main-grid">
        <section className="card">
          <div className="tabs" role="tablist">
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "image"}
              className={`tab ${activeTab === "image" ? "active" : ""}`}
              onClick={() => handleTabChange("image")}
            >
              Phát hiện Ảnh (JPG / PNG)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "video"}
              className={`tab ${activeTab === "video" ? "active" : ""}`}
              onClick={() => handleTabChange("video")}
            >
              Phát hiện Video ngắn (MP4)
            </button>
          </div>

          <form onSubmit={handleSubmit} className="upload-form">
            <div
              className={`dropzone ${isDragging ? "dragging" : ""}`}
              onDragOver={(e) => {
                e.preventDefault();
                setIsDragging(true);
              }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={handleDrop}
              onClick={() => fileInputRef.current?.click()}
            >
              <input
                ref={fileInputRef}
                type="file"
                accept={activeTab === "image" ? ".jpg,.jpeg,.png,image/jpeg,image/png" : ".mp4,video/mp4"}
                onChange={(e) => handleFileSelected(e.target.files?.[0])}
                hidden
              />
              <div className="dropzone-title">
                {selectedFile
                  ? `Đã chọn: ${selectedFile.name}`
                  : activeTab === "image"
                    ? "Kéo thả ảnh vào đây hoặc bấm để chọn file"
                    : "Kéo thả video MP4 ngắn vào đây hoặc bấm để chọn file"}
              </div>
              <div className="dropzone-hint">
                {selectedFile
                  ? `Dung lượng: ${formatBytes(selectedFile.size)} · Loại: ${selectedFile.type || "không rõ"}`
                  : activeTab === "image"
                    ? `Hỗ trợ JPG, JPEG, PNG (tối đa ${limits.max_image_size_mb} MB)`
                    : `Hỗ trợ MP4 ngắn ≤ ${limits.max_video_duration_sec}s (tối đa ${limits.max_video_size_mb} MB)`}
              </div>
            </div>

            {previewUrl && (
              <div className="preview-box">
                <div className="preview-header">
                  <span>Xem trước đầu vào</span>
                  <button type="button" className="btn-link" onClick={resetSelection}>
                    Xóa chọn
                  </button>
                </div>
                {activeTab === "image" ? (
                  <img src={previewUrl} alt="Xem trước ảnh gốc" className="media-preview" />
                ) : (
                  <video src={previewUrl} controls className="media-preview" />
                )}
              </div>
            )}

            <div className="control-row">
              <label htmlFor="conf-slider" className="control-label">
                Ngưỡng độ tin cậy (Confidence): <strong>{(confidence * 100).toFixed(0)}%</strong> (
                {confidence.toFixed(2)})
              </label>
              <input
                id="conf-slider"
                type="range"
                min="0.05"
                max="0.95"
                step="0.05"
                value={confidence}
                onChange={(e) => setConfidence(parseFloat(e.target.value))}
              />
              <div className="range-scale">
                <span>0.05 (nhạy hơn)</span>
                <span>0.50</span>
                <span>0.95 (chặt hơn)</span>
              </div>
            </div>

            <button
              type="submit"
              className="btn-primary"
              disabled={isLoading || !selectedFile}
            >
              {isLoading
                ? `Đang xử lý bằng YOLO... (${elapsedSec}s)`
                : activeTab === "image"
                  ? "Phát hiện đối tượng trong ảnh"
                  : "Phát hiện đối tượng trong video"}
            </button>

            {isLoading && (
              <div className="loading-note">
                <span className="spinner" />
                <span>
                  Đang gửi request HTTP POST tới backend và chạy suy luận trên CPU. Trên gói Cloud miễn phí,
                  request đầu tiên sau khi nghỉ có thể mất 30–60 giây để khởi động nguội (cold start).
                </span>
              </div>
            )}

            {errorMsg && (
              <div className="alert-error" role="alert">
                <strong>Không thể xử lý yêu cầu</strong>
                <p>{errorMsg}</p>
              </div>
            )}
          </form>
        </section>

        <section className="card">
          <div className="result-header">
            <h2>Kết quả phát hiện</h2>
            {imageResult && (
              <a
                href={imageResult.annotated_image}
                download={`yolo_${imageResult.filename}`}
                className="btn-secondary"
              >
                Tải ảnh đã vẽ khung
              </a>
            )}
            {videoResult && (
              <a
                href={resolveApiUrl(videoResult.download_url)}
                className="btn-secondary"
              >
                Tải video MP4 kết quả
              </a>
            )}
          </div>

          {!imageResult && !videoResult && (
            <div className="empty-state">
              <p>Chưa có kết quả.</p>
              <span>
                Chọn một ảnh JPG/PNG hoặc video ngắn MP4 ở cột bên trái rồi nhấn nút phát hiện để xem khung
                bao, độ tin cậy và thời gian xử lý thực tế.
              </span>
            </div>
          )}

          {imageResult && (
            <div className="result-content">
              <div className="stats-grid">
                <div className="stat-card">
                  <span className="stat-label">Tổng đối tượng</span>
                  <span className="stat-value">{imageResult.total_objects}</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Thời gian YOLO</span>
                  <span className="stat-value">{imageResult.processing_time_ms} ms</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Kích thước ảnh</span>
                  <span className="stat-value">
                    {imageResult.width}×{imageResult.height}
                  </span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Mô hình</span>
                  <span className="stat-value">{imageResult.model}</span>
                </div>
              </div>

              <img
                src={imageResult.annotated_image}
                alt="Ảnh đã vẽ khung đối tượng"
                className="media-result"
              />

              {Object.keys(imageResult.counts_by_class || {}).length > 0 && (
                <div className="chips">
                  {Object.entries(imageResult.counts_by_class).map(([cls, count]) => (
                    <span key={cls} className="chip">
                      {cls}: <strong>{count}</strong>
                    </span>
                  ))}
                </div>
              )}

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>#</th>
                      <th>Lớp đối tượng</th>
                      <th>Độ tin cậy</th>
                      <th>Tọa độ khung [x1, y1, x2, y2]</th>
                    </tr>
                  </thead>
                  <tbody>
                    {imageResult.detections.length === 0 ? (
                      <tr>
                        <td colSpan="4" className="td-empty">
                          Không phát hiện đối tượng nào vượt ngưỡng {imageResult.confidence_threshold}.
                        </td>
                      </tr>
                    ) : (
                      imageResult.detections.map((item, idx) => (
                        <tr key={`${item.class_name}-${idx}`}>
                          <td>{idx + 1}</td>
                          <td>
                            <strong>{item.class_name}</strong>
                          </td>
                          <td>{(item.confidence * 100).toFixed(1)}%</td>
                          <td>
                            <code>[{item.bbox.join(", ")}]</code>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {videoResult && (
            <div className="result-content">
              <div className="stats-grid">
                <div className="stat-card">
                  <span className="stat-label">Thời lượng</span>
                  <span className="stat-value">{videoResult.duration_sec}s</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Khung đã xử lý</span>
                  <span className="stat-value">{videoResult.processed_frames}</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Thời gian YOLO</span>
                  <span className="stat-value">
                    {(videoResult.processing_time_ms / 1000).toFixed(2)}s
                  </span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Đầu ra</span>
                  <span className="stat-value">
                    {videoResult.output_resolution} @ {videoResult.output_fps}fps
                  </span>
                </div>
              </div>

              <video
                key={videoResult.result_id}
                src={resolveApiUrl(videoResult.video_url)}
                controls
                className="media-result"
              />

              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Lớp đối tượng</th>
                      <th>Tổng lượt phát hiện</th>
                      <th>Số khung xuất hiện</th>
                      <th>Tối đa / khung</th>
                      <th>Độ tin cậy TB</th>
                    </tr>
                  </thead>
                  <tbody>
                    {videoResult.summary_by_class.length === 0 ? (
                      <tr>
                        <td colSpan="5" className="td-empty">
                          Không phát hiện đối tượng nào trong video ở ngưỡng {videoResult.confidence_threshold}.
                        </td>
                      </tr>
                    ) : (
                      videoResult.summary_by_class.map((row) => (
                        <tr key={row.class_name}>
                          <td>
                            <strong>{row.class_name}</strong>
                          </td>
                          <td>{row.total_frame_detections}</td>
                          <td>{row.frames_present}</td>
                          <td>{row.max_per_frame}</td>
                          <td>{(row.avg_confidence * 100).toFixed(1)}%</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
              <p className="expire-note">
                File video tạm trên server sẽ tự động dọn sau {videoResult.expires_in_sec} giây.
              </p>
            </div>
          )}

          <div className="disclaimer-box">
            <strong>Lưu ý về độ tin cậy và giới hạn mô hình:</strong> Kết quả nhận diện từ mô hình YOLO nano
            (huấn luyện sẵn trên tập COCO 80 lớp, chạy CPU) mang tính xác suất, có thể bỏ sót vật thể nhỏ/mờ
            hoặc nhận diện nhầm. Luôn kiểm tra chỉ số độ tin cậy đi kèm; video bị giới hạn thời lượng và độ phân
            giải để tránh quá tải RAM/timeout trên cloud miễn phí.
          </div>
        </section>
      </main>
    </div>
  );
}
