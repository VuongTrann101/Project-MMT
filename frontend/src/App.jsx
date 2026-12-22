import React, { useEffect, useRef, useState } from "react";
import { detectImage, detectVideo, fetchHealth, resolveApiUrl } from "./api.js";

function formatBytes(bytes) {
  if (!bytes && bytes !== 0) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function App() {
  const [activeTab, setActiveTab] = useState("image");
  const [limits, setLimits] = useState({
    max_image_size_mb: 5,
    max_video_size_mb: 20,
    max_video_duration_sec: 20,
  });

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

  useEffect(() => {
    fetchHealth()
      .then((data) => {
        if (data?.limits) {
          setLimits(data.limits);
          if (data.limits.default_confidence) {
            setConfidence(data.limits.default_confidence);
          }
        }
      })
      .catch(() => {
        // Keep default client limits if backend is waking up
      });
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
      setErrorMsg("Vui lòng chọn một file trước khi phát hiện.");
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
      const prefix = err.status ? `Lỗi HTTP ${err.status}: ` : "Lỗi kết nối: ";
      setErrorMsg(`${prefix}${err.message}`);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="page">
      <header className="topbar">
        <h1>YOLO Object Detection</h1>
      </header>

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
              Ảnh (JPG / PNG)
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={activeTab === "video"}
              className={`tab ${activeTab === "video" ? "active" : ""}`}
              onClick={() => handleTabChange("video")}
            >
              Video (MP4 ≤ {limits.max_video_duration_sec}s)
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
                  ? selectedFile.name
                  : activeTab === "image"
                    ? "Kéo thả hoặc chọn ảnh"
                    : "Kéo thả hoặc chọn video MP4"}
              </div>
              <div className="dropzone-hint">
                {selectedFile
                  ? formatBytes(selectedFile.size)
                  : activeTab === "image"
                    ? `JPG, JPEG, PNG · tối đa ${limits.max_image_size_mb} MB`
                    : `MP4 ≤ ${limits.max_video_duration_sec}s · tối đa ${limits.max_video_size_mb} MB`}
              </div>
            </div>

            {previewUrl && (
              <div className="preview-box">
                <div className="preview-header">
                  <span>Xem trước</span>
                  <button type="button" className="btn-link" onClick={resetSelection}>
                    Xóa
                  </button>
                </div>
                {activeTab === "image" ? (
                  <img src={previewUrl} alt="Xem trước ảnh" className="media-preview" />
                ) : (
                  <video src={previewUrl} controls className="media-preview" />
                )}
              </div>
            )}

            <div className="control-row">
              <label htmlFor="conf-slider" className="control-label">
                Độ tin cậy tối thiểu: <strong>{(confidence * 100).toFixed(0)}%</strong>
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
            </div>

            <button
              type="submit"
              className="btn-primary"
              disabled={isLoading || !selectedFile}
            >
              {isLoading ? (
                <span className="btn-loading">
                  <span className="spinner" />
                  Đang xử lý... ({elapsedSec}s)
                </span>
              ) : (
                "Phát hiện đối tượng"
              )}
            </button>

            {errorMsg && (
              <div className="alert-error" role="alert">
                {errorMsg}
              </div>
            )}
          </form>
        </section>

        <section className="card">
          <div className="result-header">
            <h2>Kết quả</h2>
            {imageResult && (
              <a
                href={imageResult.annotated_image}
                download={`yolo_${imageResult.filename}`}
                className="btn-secondary"
              >
                Tải ảnh
              </a>
            )}
            {videoResult && (
              <a
                href={resolveApiUrl(videoResult.download_url)}
                className="btn-secondary"
              >
                Tải video
              </a>
            )}
          </div>

          {!imageResult && !videoResult && (
            <div className="empty-state">
              Chọn ảnh hoặc video rồi nhấn <strong>Phát hiện đối tượng</strong>.
            </div>
          )}

          {imageResult && (
            <div className="result-content">
              <div className="stats-grid">
                <div className="stat-card">
                  <span className="stat-label">Đối tượng</span>
                  <span className="stat-value">{imageResult.total_objects}</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Thời gian xử lý</span>
                  <span className="stat-value">{imageResult.processing_time_ms} ms</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Kích thước</span>
                  <span className="stat-value">
                    {imageResult.width}×{imageResult.height}
                  </span>
                </div>
              </div>

              <img
                src={imageResult.annotated_image}
                alt="Kết quả phát hiện"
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
                      <th>Lớp</th>
                      <th>Độ tin cậy</th>
                      <th>Khung [x1, y1, x2, y2]</th>
                    </tr>
                  </thead>
                  <tbody>
                    {imageResult.detections.length === 0 ? (
                      <tr>
                        <td colSpan="4" className="td-empty">
                          Không phát hiện đối tượng nào.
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
                  <span className="stat-label">Khung hình</span>
                  <span className="stat-value">{videoResult.processed_frames}</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Thời gian xử lý</span>
                  <span className="stat-value">
                    {(videoResult.processing_time_ms / 1000).toFixed(2)}s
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
                      <th>Lớp</th>
                      <th>Tổng lượt</th>
                      <th>Số khung</th>
                      <th>Tối đa/khung</th>
                      <th>Độ tin cậy TB</th>
                    </tr>
                  </thead>
                  <tbody>
                    {videoResult.summary_by_class.length === 0 ? (
                      <tr>
                        <td colSpan="5" className="td-empty">
                          Không phát hiện đối tượng nào.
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
            </div>
          )}
        </section>
      </main>
    </div>
  );
}
