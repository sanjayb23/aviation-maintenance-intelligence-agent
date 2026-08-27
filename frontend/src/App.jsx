import { useState } from "react";
import "./index.css";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";


const getConflictNotionContent = (conflict) =>
  conflict?.notion_content ||
  conflict?.notion_text ||
  conflict?.current_notion_content ||
  conflict?.notion ||
  conflict?.result?.notion_content ||
  conflict?.result?.notion_text ||
  conflict?.result?.current_notion_content ||
  conflict?.result?.notion ||
  "";

const getConflictSuperDocsContent = (conflict) =>
  conflict?.superdocs_content ||
  conflict?.superdocs_text ||
  conflict?.current_superdocs_content ||
  conflict?.proposed_content ||
  conflict?.content_after ||
  conflict?.superdocs ||
  conflict?.result?.superdocs_content ||
  conflict?.result?.superdocs_text ||
  conflict?.result?.current_superdocs_content ||
  conflict?.result?.proposed_content ||
  conflict?.result?.content_after ||
  conflict?.result?.superdocs ||
  "";

const normalizeConflictText = (value) =>
  String(value ?? "")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();

const deduplicateConflicts = (items) => {
  if (!Array.isArray(items)) {
    return [];
  }

  const seen = new Set();
  const unique = [];

  for (const conflict of items) {
    const notion = normalizeConflictText(
      getConflictNotionContent(conflict)
    );

    const superdocs = normalizeConflictText(
      getConflictSuperDocsContent(conflict)
    );

    /*
     * The visible content is the source of truth.
     * Ignore backend conflict IDs here because the same
     * conflict may be returned with different IDs.
     */
    const key = `${notion}|||${superdocs}`;

    if (seen.has(key)) {
      continue;
    }

    seen.add(key);
    unique.push(conflict);
  }

  return unique;
};

function App() {
  const [pageId, setPageId] = useState(
    "3c57a32bd8c280719b74ecc83a1c7530"
  );

  const [documentId, setDocumentId] = useState(
    "4c5cfd5a-efbf-4272-a38c-07b3ce738161"
  );

  const [status, setStatus] = useState("Ready");
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const [previewData, setPreviewData] = useState(null);
  const [syncResults, setSyncResults] = useState([]);
  const [conflicts, setConflicts] = useState([]);
  const [approvals, setApprovals] = useState([]);
  const [error, setError] = useState("");
  const [exportJob, setExportJob] = useState(null);

  // --------------------------------------------------
  // PREVIEW
  // --------------------------------------------------

  const previewSync = async () => {
    if (!pageId.trim() || !documentId.trim()) {
      setMessage(
        "Please enter both Notion Page ID and SuperDocs Document ID."
      );
      return;
    }

    setLoading(true);
    setStatus("Checking...");
    setMessage("");
    setError("");
    setConflicts([]);
    setSyncResults([]);
    setApprovals([]);

    try {
      const response = await fetch(
        `${API_BASE_URL}/sync/preview?page_id=${encodeURIComponent(
          pageId
        )}&superdocs_document_id=${encodeURIComponent(
          documentId
        )}`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify([]),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Preview failed."
        );
      }

      const previewConflicts = deduplicateConflicts(
        Array.isArray(data?.conflicts) ? data.conflicts : []
      );

      setPreviewData({
        ...data,
        conflicts: previewConflicts,
      });
      setConflicts(previewConflicts);

      setStatus("Preview complete");

      setMessage(
        `Found ${
          previewConflicts.length
        } conflict(s). No changes were committed.`
      );
    } catch (err) {
      setStatus("Error");
      setError(err.message);
      setMessage(err.message);
    } finally {
      setLoading(false);
    }
  };

  // --------------------------------------------------
  // RUN SYNCHRONIZATION
  // --------------------------------------------------

  const runSynchronization = async () => {
    if (!pageId.trim() || !documentId.trim()) {
      setMessage(
        "Please enter both document IDs."
      );
      return;
    }

    setLoading(true);
    setStatus("Synchronizing...");
    setMessage("");
    setError("");
    setSyncResults([]);
    setApprovals([]);

    try {
      const response = await fetch(
        `${API_BASE_URL}/sync/run?page_id=${encodeURIComponent(
        pageId
      )}&superdocs_document_id=${encodeURIComponent(
        documentId
      )}`,
      {
        method: "POST",
      }
    );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          data.detail || "Synchronization failed."
        );
      }

      console.log("========== FULL SYNC RESPONSE ==========");
      console.log(JSON.stringify(data, null, 2));
      console.log("========================================");

      const results =
        Array.isArray(data?.results)
          ? data.results
          : Array.isArray(data?.result?.results)
          ? data.result.results
          : Array.isArray(data?.result)
          ? data.result
          : Array.isArray(data?.data?.results)
          ? data.data.results
          : [];

      console.log("========== SYNC RESULTS ==========");
      console.log(JSON.stringify(results, null, 2));
      console.log("==================================");

      setSyncResults(results);

      // Find SuperDocs changes waiting for approval.
      const pending = results.filter(
        (item) =>
          item.status === "pending_approval"
      );

      console.log("PENDING APPROVALS:", pending);

      setApprovals(pending);

      // The backend is the source of truth for conflicts.
      // Do not try to reconstruct conflicts by filtering arbitrary result items.
      let backendConflicts =
        Array.isArray(data?.conflicts)
          ? data.conflicts
          : Array.isArray(data?.result?.conflicts)
          ? data.result.conflicts
          : Array.isArray(data?.data?.conflicts)
          ? data.data.conflicts
          : [];

      /*
       * Only use explicitly returned conflict objects.
       * Do not convert arbitrary synchronization result rows
       * into conflicts.
       */
      if (backendConflicts.length === 0) {
        backendConflicts = results.filter((item) => {
          const status = String(
            item?.status ||
              item?.result?.status ||
              ""
          ).toLowerCase();

          const type = String(
            item?.type ||
              item?.result?.type ||
              ""
          ).toLowerCase();

          const action = String(
            item?.action ||
              item?.result?.action ||
              ""
          ).toLowerCase();

          return (
            Boolean(item?.conflict) ||
            status === "conflict" ||
            status === "conflict_detected" ||
            type === "conflict" ||
            type === "conflict_detected" ||
            action === "conflict"
          );
        });
      }

      backendConflicts =
        deduplicateConflicts(backendConflicts);

      console.log(
        "========== NORMALIZED CONFLICTS =========="
      );
      console.log(
        JSON.stringify(backendConflicts, null, 2)
      );
      console.log(
        "=========================================="
      );

      setConflicts(backendConflicts);

      // The top statistics card is based on previewData, so update
      // its conflict count after the real synchronization run.
      setPreviewData((current) =>
        current
          ? {
              ...current,
              conflicts: backendConflicts,
            }
          : {
              notion_blocks: data?.notion_blocks ?? 0,
              superdocs_blocks:
                data?.superdocs_blocks ?? 0,
              mappings: data?.mappings ?? 0,
              conflicts: backendConflicts,
            }
      );

      setStatus("Synchronization analyzed");

      setMessage(
        `Synchronization completed. ${pending.length} approval(s) required and ${backendConflicts.length} conflict(s) detected.`
      );
    } catch (err) {
      console.error(
        "SYNC ERROR:",
        err
      );

      setStatus("Error");
      setError(err.message);
      setMessage(err.message);
    } finally {
      setLoading(false);
    }
  };

  // --------------------------------------------------
  // GET JOB ID
  // --------------------------------------------------

  const getJobId = (approval) => {
    console.log(
      "Looking for job ID in approval:",
      approval
    );

    const jobId =
      approval?.job_id ||
      approval?.jobId ||
      approval?.result?.job_id ||
      approval?.result?.jobId ||
      approval?.result?.job?.id ||
      approval?.result?.data?.job_id ||
      approval?.result?.result?.job_id ||
      approval?.result?.result?.jobId ||
      approval?.result?.result?.job?.id ||
      approval?.result?.result?.data?.job_id;

    console.log(
      "RESOLVED JOB ID:",
      jobId
    );

    return jobId;
  };

  // --------------------------------------------------
  // RESPONSE HELPERS
  // --------------------------------------------------

  const getValue = (obj, paths) => {
    for (const path of paths) {
      let value = obj;

      for (const key of path.split(".")) {
        value = value?.[key];
      }

      if (
        value !== undefined &&
        value !== null &&
        String(value).trim() !== ""
      ) {
        return value;
      }
    }

    return "";
  };

  const findNestedString = (obj, keyNames) => {
    if (obj === null || obj === undefined) {
      return "";
    }

    if (typeof obj !== "object") {
      return "";
    }

    if (Array.isArray(obj)) {
      for (const item of obj) {
        const found = findNestedString(item, keyNames);
        if (found) {
          return found;
        }
      }
      return "";
    }

    for (const [key, value] of Object.entries(obj)) {
      const normalizedKey = key
        .toLowerCase()
        .replace(/[-\s]/g, "_");

      if (
        keyNames.includes(normalizedKey) &&
        typeof value === "string" &&
        value.trim()
      ) {
        return value;
      }
    }

    for (const value of Object.values(obj)) {
      if (value && typeof value === "object") {
        const found = findNestedString(value, keyNames);
        if (found) {
          return found;
        }
      }
    }

    return "";
  };

  // Conflict content helpers are defined once above App().

  // Conflict content helpers are defined once above App().

  const getApprovalContent = (approval) => {
    return getValue(approval, [
      "content",
      "content_after",
      "proposed_content",
      "result.content",
      "result.content_after",
      "result.proposed_content",
      "result.result.content",
      "result.result.content_after",
      "result.result.proposed_content",
    ]);
  };

  const getApprovalSessionId = (approval) => {
    return getValue(approval, [
      "session_id",
      "sessionId",
      "result.session_id",
      "result.sessionId",
      "result.result.session_id",
      "result.result.sessionId",
    ]);
  };

  // --------------------------------------------------
  // APPROVE SUPERDOCS
  // --------------------------------------------------

  const approveSuperDocs = async (approval) => {
    console.log("=================================");
    console.log("APPROVE BUTTON PRESSED");
    console.log("APPROVAL OBJECT:", approval);
    console.log("=================================");

    const mappingId = approval?.mapping_id;

    // Use the exact SuperDocs session ID returned by the backend.
    // Do not generate a fallback session ID.
    const sessionId = getApprovalSessionId(approval);

    const jobId = getJobId(approval);

    const syncedContent = getApprovalContent(approval);

    console.log("mapping_id:", mappingId);
    console.log("session_id:", sessionId);
    console.log("job_id:", jobId);
    console.log("synced_content:", syncedContent);

    if (!mappingId) {
      setError("Mapping ID was not returned by the backend.");
      return;
    }

    if (!sessionId) {
      console.error(
        "NO SUPERDOCS SESSION ID FOUND:",
        approval
      );

      setError(
        "SuperDocs session ID was not returned by the backend. Check the Run Synchronization response."
      );
      return;
    }

    if (!jobId) {
      console.error(
        "NO JOB ID FOUND IN APPROVAL OBJECT:",
        approval
      );

      setError(
        "SuperDocs job ID was not returned by the backend. Check the Run Synchronization response."
      );
      return;
    }

    setLoading(true);
    setStatus("Approving...");
    setMessage("");
    setError("");

    try {
      const query = new URLSearchParams({
        mapping_id: mappingId,
        job_id: jobId,
        approved: "true",
        session_id: sessionId,
        synced_content: syncedContent,
      });

      const url =
        `${API_BASE_URL}/sync/approve-superdocs?${query.toString()}`;

      console.log("APPROVAL REQUEST:", url);

      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      });

      const data = await response.json();

      console.log("APPROVAL RESPONSE:", data);

      if (!response.ok) {
        throw new Error(
          data.detail || "Approval failed."
        );
      }

      setApprovals((current) =>
        current.filter(
          (item) => item.mapping_id !== mappingId
        )
      );

      setSyncResults((current) =>
        current.map((item) =>
          item.mapping_id === mappingId
            ? {
                ...item,
                status: "approved",
              }
            : item
        )
      );

      setStatus("Approved");
      setMessage(
        "SuperDocs synchronization was approved successfully."
      );

      console.log("APPROVAL COMPLETED SUCCESSFULLY");
    } catch (err) {
      console.error("APPROVAL ERROR:", err);

      setStatus("Error");
      setError(err.message);
      setMessage(err.message);
    } finally {
      setLoading(false);
    }
  };

  // --------------------------------------------------
  // REJECT SUPERDOCS
  // --------------------------------------------------

  const rejectSuperDocs = async (approval) => {
    console.log("REJECT BUTTON PRESSED");
    console.log("APPROVAL OBJECT:", approval);

    const mappingId = approval?.mapping_id;

    // Use the exact SuperDocs session ID returned by the backend.
    const sessionId = getApprovalSessionId(approval);

    const jobId = getJobId(approval);

    const syncedContent = getApprovalContent(approval);

    console.log("mapping_id:", mappingId);
    console.log("session_id:", sessionId);
    console.log("job_id:", jobId);

    if (!mappingId) {
      setError("Mapping ID was not returned by the backend.");
      return;
    }

    if (!sessionId) {
      setError(
        "SuperDocs session ID was not returned by the backend."
      );
      return;
    }

    if (!jobId) {
      setError(
        "SuperDocs job ID was not returned by the backend."
      );
      return;
    }

    setLoading(true);
    setStatus("Rejecting...");
    setMessage("");
    setError("");

    try {
      const query = new URLSearchParams({
        mapping_id: mappingId,
        job_id: jobId,
        approved: "false",
        session_id: sessionId,
        synced_content: syncedContent,
      });

      const url =
        `${API_BASE_URL}/sync/approve-superdocs?${query.toString()}`;

      console.log("REJECTION REQUEST:", url);

      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
      });

      const data = await response.json();

      console.log("REJECTION RESPONSE:", data);

      if (!response.ok) {
        throw new Error(
          data.detail || "Rejection failed."
        );
      }

      setApprovals((current) =>
        current.filter(
          (item) => item.mapping_id !== mappingId
        )
      );

      setSyncResults((current) =>
        current.map((item) =>
          item.mapping_id === mappingId
            ? {
                ...item,
                status: "rejected",
              }
            : item
        )
      );

      setStatus("Rejected");
      setMessage("SuperDocs synchronization was rejected.");
    } catch (err) {
      console.error("REJECTION ERROR:", err);

      setStatus("Error");
      setError(err.message);
      setMessage(err.message);
    } finally {
      setLoading(false);
    }
  };

  // --------------------------------------------------
  // RESOLVE SYNC CONFLICT
  // --------------------------------------------------

 const resolveConflict = async (conflict, resolution) => {
  setLoading(true);
  setStatus("Resolving...");
  setMessage("");
  setError("");

  try {
    const conflictPayload = conflict?.conflict || conflict;

    const response = await fetch(
  `${API_BASE_URL}/sync/resolve?superdocs_document_id=${encodeURIComponent(
    documentId
  )}`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          conflict: {
            ...conflictPayload,
            mapping_id: conflictPayload?.mapping_id,
          },
          request: {
            resolution: resolution,
          },
        }),
      }
    );

    const data = await response.json();

    console.log(
      "========== CONFLICT RESOLUTION RESPONSE =========="
    );
    console.log(JSON.stringify(data, null, 2));
    console.log(
      "==================================================="
    );

    if (!response.ok) {
      const detail =
        typeof data.detail === "string"
          ? data.detail
          : data.detail
          ? JSON.stringify(data.detail, null, 2)
          : "Conflict resolution failed.";

      throw new Error(detail);
    }

    /*
     * IMPORTANT:
     * If the backend created a SuperDocs approval job,
     * add that approval to the existing approval list.
     */
    const approval =
      data?.approval ||
      data?.result?.approval ||
      data?.pending_approval ||
      data?.result?.pending_approval ||
      null;

    if (
      resolution === "notion" &&
      approval
    ) {
      console.log(
        "========== PENDING SUPERDOCS APPROVAL =========="
      );
      console.log(
        JSON.stringify(approval, null, 2)
      );
      console.log(
        "================================================="
      );

      setApprovals((current) => [
        ...current,
        approval,
      ]);

      setConflicts((current) =>
        current.filter(
          (item) => item !== conflict
        )
      );

      setPreviewData((current) =>
        current
          ? {
              ...current,
              conflicts:
                current.conflicts?.filter(
                  (item) => item !== conflict
                ) || [],
            }
          : current
      );

      setStatus("Pending approval");

      setMessage(
        "Notion content selected. The SuperDocs change is waiting for human approval."
      );

      return;
    }

    /*
     * If there is no approval object, do not pretend
     * that SuperDocs was changed.
     */
    if (resolution === "notion") {
      throw new Error(
        "The conflict was resolved, but the backend did not return a SuperDocs approval job."
      );
    }

    /*
     * SuperDocs was selected as the winning value.
     */
    setConflicts((current) =>
      current.filter(
        (item) => item !== conflict
      )
    );

    setPreviewData((current) =>
      current
        ? {
            ...current,
            conflicts:
              current.conflicts?.filter(
                (item) => item !== conflict
              ) || [],
          }
        : current
    );

    setStatus("Conflict resolved");

    setMessage(
      "Conflict resolved using SuperDocs content."
    );
  } catch (err) {
    console.error(
      "CONFLICT RESOLUTION ERROR:",
      err
    );

    setStatus("Error");
    setError(err.message);
    setMessage(err.message);
  } finally {
    setLoading(false);
  }
};
    const exportDocument = async () => {
  if (!documentId.trim()) {
    setError("Please enter a SuperDocs Document ID.");
    return;
  }

  setLoading(true);
  setStatus("Starting export...");
  setMessage("");
  setError("");
  setExportJob(null);

  try {
    const response = await fetch(
      `${API_BASE_URL}/exports/docx`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          document_id: documentId.trim(),
          filename:
            "aviation-maintenance-export.docx",
        }),
      }
    );

    const data = await response.json();

    if (!response.ok) {
      throw new Error(
        data.detail ||
        "Export could not be started."
      );
    }

    setExportJob(data);

    setStatus("Export queued");

    setMessage(
      "Large DOCX export is running in the background."
    );

    let statusUrl = data.status_url;

    if (
      statusUrl &&
      statusUrl.startsWith("/")
    ) {
      statusUrl =
        `${API_BASE_URL}${statusUrl}`;
    }

    for (;;) {
      await new Promise(
        (resolve) =>
          setTimeout(resolve, 1000)
      );

      const statusResponse =
        await fetch(statusUrl);

      const statusData =
        await statusResponse.json();

      if (!statusResponse.ok) {
        throw new Error(
          statusData.detail ||
          "Could not read export status."
        );
      }

      setExportJob(
        (current) => ({
          ...current,
          ...statusData,
        })
      );

      if (
        statusData.status ===
        "completed"
      ) {
        const downloadUrl =
          `${API_BASE_URL}/exports/` +
          `${statusData.job_id}/download`;

        const link =
          document.createElement("a");

        link.href = downloadUrl;

        link.download =
          statusData.filename ||
          "export.docx";

        document.body.appendChild(
          link
        );

        link.click();

        link.remove();

        setStatus(
          "Export complete"
        );

        setMessage(
          "DOCX export is ready and the download has started."
        );

        break;
      }

      if (
        statusData.status ===
        "failed"
      ) {
        throw new Error(
          statusData.error ||
          "DOCX export failed."
        );
      }

      setStatus(
        statusData.status ===
        "processing"
          ? "Exporting..."
          : "Export queued"
      );
    }

  } catch (err) {

    console.error(
      "EXPORT ERROR:",
      err
    );

    setStatus("Error");

    setError(err.message);

    setMessage(err.message);

  } finally {

    setLoading(false);
  }
};
  // --------------------------------------------------
  // UI
  // --------------------------------------------------

  return (
    <div className="app">

      {/* HEADER */}

      <header className="topbar">
        <div className="brand">

          <div className="brand-icon">
            
          </div>

          <div>
            <h1>
              Aviation Maintenance
            </h1>

            <p>
              Document Intelligence Agent
            </p>
          </div>

        </div>

        <div className="system-status">
          <span className="status-dot"></span>
          Backend Ready
        </div>
      </header>

      <main className="container">

        {/* HERO */}

        <section className="hero">

          <div>

            <span className="eyebrow">
              DOCUMENT SYNCHRONIZATION
            </span>

            <h2>
              Keep maintenance documentation
              <span> synchronized.</span>
            </h2>

            <p>
              Safely compare maintenance
              information between Notion and
              SuperDocs, detect conflicts,
              and require human approval
              before external changes are
              committed.
            </p>

          </div>

          <div className="hero-card">

            <div className="hero-card-icon">
              AI
            </div>

            <div>

              <strong>
                Sync Engine
              </strong>

              <span>
                Conflict-aware synchronization
              </span>

            </div>

          </div>

        </section>

        {/* CONFIGURATION */}

        <section className="workspace">

          <div className="section-heading">

            <div>

              <span className="section-number">
                01
              </span>

              <div>

                <h3>
                  Configure synchronization
                </h3>

                <p>
                  Enter the documents you want
                  to compare.
                </p>

              </div>

            </div>

            <span className="safe-badge">
              ● No changes committed
            </span>

          </div>

          <div className="form-grid">

            <div className="input-group">

              <label htmlFor="pageId">
                Notion Page ID
              </label>

              <input
                id="pageId"
                type="text"
                value={pageId}
                onChange={(event) =>
                  setPageId(
                    event.target.value
                  )
                }
              />

              <small>
                The Notion page containing
                the maintenance information.
              </small>

            </div>

            <div className="input-group">

              <label htmlFor="documentId">
                SuperDocs Document ID
              </label>

              <input
                id="documentId"
                type="text"
                value={documentId}
                onChange={(event) =>
                  setDocumentId(
                    event.target.value
                  )
                }
              />

              <small>
                The SuperDocs document to
                compare against.
              </small>

            </div>

          </div>

          <div className="action-row">

            <button
              className="primary-button"
              onClick={previewSync}
              disabled={loading}
            >
              {loading
                ? "Checking..."
                : "Preview Synchronization"}

              <span>
                →
              </span>
            </button>

            {previewData && (
              <button
                className="primary-button"
                onClick={
                  runSynchronization
                }
                disabled={loading}
              >
                Run Synchronization

                <span>
                  →
                </span>
              </button>
            )}
            <button
              type="button"
              className="secondary-button"
              onClick={exportDocument}
              disabled={loading}
            >
              {exportJob?.status === "processing"
                ? "Exporting..."
                : "Export DOCX"}

              <span>
                ↓
              </span>
            </button>

            <div className="status-message">

              <span className="status-label">
                {status}
              </span>

              {message && (
                <span>
                  {message}
                </span>
              )}

            </div>

          </div>

          {/* STATS */}

          {previewData && (
            <div className="stats-grid">

              <div className="stat-card">

                <strong>
                  {previewData.notion_blocks}
                </strong>

                <span>
                  Notion blocks
                </span>

              </div>

              <div className="stat-card">

                <strong>
                  {previewData.superdocs_blocks}
                </strong>

                <span>
                  SuperDocs blocks
                </span>

              </div>

              <div className="stat-card">

                <strong>
                  {previewData.mappings}
                </strong>

                <span>
                  Mapped blocks
                </span>

              </div>

              <div className="stat-card">

                <strong>
                  {previewData.conflicts?.length ||
                    0}
                </strong>

                <span>
                  Conflicts
                </span>

              </div>

            </div>
          )}

        </section>

        {/* WORKFLOW */}

        <section className="workflow">

          <div className="section-heading">

            <div>

              <span className="section-number">
                02
              </span>

              <div>

                <h3>
                  Synchronization workflow
                </h3>

                <p>
                  Changes are analyzed before
                  anything is committed.
                </p>

              </div>

            </div>

          </div>

          <div className="workflow-grid">

            <div className="workflow-card active">

              <div className="workflow-number">
                01
              </div>

              <div className="workflow-icon">
                ↔
              </div>

              <h4>
                Compare
              </h4>

              <p>
                Read the current Notion and
                SuperDocs content.
              </p>

            </div>

            <div className="workflow-line"></div>

            <div className="workflow-card">

              <div className="workflow-number">
                02
              </div>

              <div className="workflow-icon">
                ⌁
              </div>

              <h4>
                Detect
              </h4>

              <p>
                Identify changes and
                conflicting edits.
              </p>

            </div>

            <div className="workflow-line"></div>

            <div className="workflow-card">

              <div className="workflow-number">
                03
              </div>

              <div className="workflow-icon">
                ✓
              </div>

              <h4>
                Approve
              </h4>

              <p>
                Human approval is required
                before external changes.
              </p>

            </div>

          </div>

        </section>

        {/* APPROVALS */}

        {approvals.length > 0 && (
          <section className="results">

            <div className="section-heading">

              <div>

                <span className="section-number">
                  03
                </span>

                <div>

                  <h3>
                    Pending approval
                  </h3>

                  <p>
                    SuperDocs changes require
                    human approval before they
                    are committed.
                  </p>

                </div>

              </div>

            </div>

            {approvals.map(
              (approval, index) => (

                <div
                  className="conflict-card"
                  key={
                    approval.mapping_id ||
                    index
                  }
                >

                  <div className="conflict-header">

                    <strong>
                      SuperDocs change{" "}
                      {index + 1}
                    </strong>

                    <span>
                      Pending approval
                    </span>

                  </div>

                  <div className="conflict-columns">

                    <div>

                      <label>
                        Proposed content
                      </label>

                      <p>
                        {getApprovalContent(approval) ||
                          "No content preview available."}
                      </p>

                    </div>

                  </div>

                  <div className="action-row">

                    <button
                      type="button"
                      className="primary-button"
                      disabled={loading}
                      onClick={() => {
                        console.log(
                          "APPROVE UI CLICK",
                          approval
                        );

                        approveSuperDocs(
                          approval
                        );
                      }}
                    >
                      Approve

                      <span>
                        ✓
                      </span>

                    </button>

                    <button
                      type="button"
                      className="secondary-button"
                      disabled={loading}
                      onClick={() => {
                        console.log(
                          "REJECT UI CLICK",
                          approval
                        );

                        rejectSuperDocs(
                          approval
                        );
                      }}
                    >
                      Reject
                    </button>

                  </div>

                </div>

              )
            )}

          </section>
        )}

        {/* RESULTS */}

        <section className="results">

          <div className="section-heading">

            <div>

              <span className="section-number">
                04
              </span>

              <div>

                <h3>
                  Sync results
                </h3>

                <p>
                  Conflicts and synchronization
                  information will appear here.
                </p>

              </div>

            </div>

          </div>

          {error && (
            <div className="conflict-card">

              <div className="conflict-header">

                <strong>
                  Error
                </strong>

                <span>
                  Synchronization failed
                </span>

              </div>

              <p>
                {error}
              </p>

            </div>
          )}

          {conflicts.length > 0 ? (

            <div className="conflict-list">

              {conflicts.map(
                (conflict, index) => (

                  <div
                    className="conflict-card"
                    key={index}
                  >

                    <div className="conflict-header">

                      <strong>
                        Conflict {index + 1}
                      </strong>

                      <span>
                        Human resolution required
                      </span>

                    </div>

                    <div className="conflict-columns">

                      <div>

                        <label>
                          Notion
                        </label>

                        <p>
                          {getConflictNotionContent(conflict) ||
                            "No Notion content returned by backend."}
                        </p>

                      </div>

                      <div>

                        <label>
                          SuperDocs
                        </label>

                        <p>
                          {getConflictSuperDocsContent(conflict) ||
                            "No SuperDocs content returned by backend."}
                        </p>

                      </div>

                    </div>
                                        <div className="action-row">
                      <button
                        type="button"
                        className="primary-button"
                        disabled={loading}
                        onClick={() =>
                          resolveConflict(
                            conflict,
                            "notion"
                          )
                        }
                      >
                        Use Notion
                        <span>→</span>
                      </button>

                      <button
                        type="button"
                        className="secondary-button"
                        disabled={loading}
                        onClick={() =>
                          resolveConflict(
                            conflict,
                            "superdocs"
                          )
                        }
                      >
                        Use SuperDocs
                        <span>→</span>
                      </button>
                    </div>

                  </div>

                )
              )}

            </div>

          ) : syncResults.length > 0 ? (

            <div className="empty-state">

              <div className="empty-icon">
                ✓
              </div>

              <h4>
                Synchronization analyzed
              </h4>

              <p>
                The synchronization workflow
                completed successfully.
              </p>

            </div>

          ) : (

            <div className="empty-state">

              <div className="empty-icon">
                ✓
              </div>

              <h4>
                No conflicts detected
              </h4>

              <p>
                Run a synchronization preview
                to analyze the selected
                documents.
              </p>

            </div>

          )}

        </section>

      </main>

      <footer>

        <span>
          Aviation Maintenance Intelligence
          Agent
        </span>

        <span>
          Safe synchronization • Human
          approval • Auditability
        </span>

      </footer>

    </div>
  );
}

export default App;