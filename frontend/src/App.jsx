import React, { useState, useEffect, useRef } from "react";
import {
  ShieldAlert,
  UploadCloud,
  MessageSquare,
  LayoutDashboard,
  GitCompare,
  FileText,
  Sun,
  Moon,
  CheckCircle,
  AlertTriangle,
  X,
  ArrowRight,
  TrendingDown,
  ChevronRight,
  Download,
  Search,
  MessageCircle,
  HelpCircle,
  Send,
  Loader
} from "lucide-react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
  RadialBarChart,
  RadialBar
} from "recharts";

const API_BASE = "http://127.0.0.1:8000";

// Mock fallbacks for offline demo
const MOCK_DOCUMENTS = [
  { id: 1, filename: "Company_Data_Protection_Policy.pdf", framework: "GDPR", upload_time: "2026-06-08T10:00:00.000Z", total_pages: 12, chunks_count: 45, risk_score: 68, risk_level: "Medium" },
  { id: 2, filename: "ISO_Compliance_Guidelines_v4.pdf", framework: "ISO27001", upload_time: "2026-06-08T10:02:00.000Z", total_pages: 8, chunks_count: 32, risk_score: 45, risk_level: "Medium" },
  { id: 3, filename: "HIPAA_Security_Controls_Review.pdf", framework: "HIPAA", upload_time: "2026-06-08T10:03:00.000Z", total_pages: 15, chunks_count: 58, risk_score: 55, risk_level: "Medium" },
  { id: 4, filename: "SOC2_Trust_Services_Policy_Draft.pdf", framework: "SOC2", upload_time: "2026-06-08T10:04:00.000Z", total_pages: 18, chunks_count: 72, risk_score: 75, risk_level: "High" }
];

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [darkMode, setDarkMode] = useState(true);
  const [isBackendConnected, setIsBackendConnected] = useState(false);
  const [documents, setDocuments] = useState(MOCK_DOCUMENTS);
  const [selectedDocId, setSelectedDocId] = useState(1);
  const [dashboardStats, setDashboardStats] = useState({
    total_documents: 4,
    avg_risk_score: 60.75,
    critical_gaps_count: 10,
    compliance_coverage: 67.5,
    recent_activity: [
      { id: 1, action: "REPORT_GENERATE", details: "Generated PDF audit report for Document 4", timestamp: "2026-06-08T10:05:00.000Z" },
      { id: 2, action: "RISK_AUDIT", details: "Audited Document 4 against SOC2. Score: 75", timestamp: "2026-06-08T10:04:00.000Z" },
      { id: 3, action: "INGEST_COMPLETE", details: "Ingested SOC2_Trust_Services_Policy_Draft.pdf: 18 pages, 72 chunks", timestamp: "2026-06-08T10:04:00.000Z" }
    ]
  });

  // Risk Audit Report state
  const [riskReport, setRiskReport] = useState(null);
  const [timelineLogs, setTimelineLogs] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState({});
  const [toasts, setToasts] = useState([]);

  // Chat state
  const [chatInput, setChatInput] = useState("");
  const [chatHistory, setChatHistory] = useState({
    1: [
      { sender: "ai", text: "Hello! Ask me any questions about the data protection policy. I will answer based on context and cite sources.", sources: [], confidence: 1.0 }
    ]
  });

  // Comparison state
  const [compDocA, setCompDocA] = useState(1);
  const [compDocB, setCompDocB] = useState(2);
  const [compResults, setCompResults] = useState(null);

  // Upload state
  const [uploadFile, setUploadFile] = useState(null);
  const [uploadFramework, setUploadFramework] = useState("SOC2");
  const [uploadStep, setUploadStep] = useState(0); // 0: idle, 1: ingesting, 2: context, 3: auditing, 4: done

  // Toast helper
  const showToast = (message, type = "success") => {
    const id = Date.now();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 4000);
  };

  // Check health on load
  const checkHealth = async () => {
    try {
      const res = await fetch(`${API_BASE}/health`);
      if (res.ok) {
        setIsBackendConnected(true);
        loadDocuments();
        loadDashboardStats();
        loadAuditLogs();
      } else {
        setIsBackendConnected(false);
      }
    } catch (e) {
      setIsBackendConnected(false);
    }
  };

  useEffect(() => {
    checkHealth();
    const interval = setInterval(checkHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  // API Call: Fetch Documents
  const loadDocuments = async () => {
    if (!isBackendConnected) return;
    try {
      const res = await fetch(`${API_BASE}/api/documents`);
      const data = await res.json();
      if (data && data.length > 0) {
        setDocuments(data);
        // Default select first doc
        if (!selectedDocId) {
          setSelectedDocId(data[0].id);
        }
      }
    } catch (e) {
      console.error(e);
    }
  };

  // API Call: Fetch Dashboard Stats
  const loadDashboardStats = async () => {
    if (!isBackendConnected) return;
    try {
      const res = await fetch(`${API_BASE}/api/dashboard`);
      const data = await res.json();
      if (data) setDashboardStats(data);
    } catch (e) {
      console.error(e);
    }
  };

  // API Call: Fetch Audit Logs
  const loadAuditLogs = async () => {
    if (!isBackendConnected) return;
    try {
      const res = await fetch(`${API_BASE}/api/audit_logs`);
      const data = await res.json();
      if (data) setAuditLogs(data);
    } catch (e) {
      console.error(e);
    }
  };

  // Load Risk Assessment details for selected document
  const loadRiskReport = async (docId) => {
    setLoading((prev) => ({ ...prev, risk: true }));
    try {
      if (isBackendConnected) {
        // Find document details
        const doc = documents.find((d) => d.id === docId);
        const framework = doc ? doc.framework : "SOC2";

        const res = await fetch(`${API_BASE}/api/analyze_risk`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ document_id: docId, framework })
        });
        const data = await res.json();
        setRiskReport(data);

        // Fetch Timeline logs
        const timelineRes = await fetch(`${API_BASE}/api/documents/${docId}/timeline`);
        const timelineData = await timelineRes.json();
        setTimelineLogs(timelineData);
      } else {
        // Fallback Mock Audit
        const mockDoc = MOCK_DOCUMENTS.find((d) => d.id === docId) || MOCK_DOCUMENTS[0];
        const framework = mockDoc.framework;
        
        let mockRisk;
        if (framework === "GDPR") {
          mockRisk = {
            risk_score: 68, risk_level: "Medium",
            score_breakdown: { access_control: 75, incident_response: 45, data_retention: 30, encryption: 85 },
            executive_summary: { compliance_maturity: "Moderate compliance maturity with major data retention gaps.", strengths: ["Strong access restrictions", "Basic data encryption"], weaknesses: ["Undefined data deletion schedule", "Poor breach notification readiness"], overall_risk: "Medium" },
            identified_gaps: [
              "Missing detailed Article 30 Records of Processing Activities (RoPA).",
              "No explicit 72-hour breach notification procedures defined.",
              "Data deletion protocols lack timeline specification."
            ],
            recommendations: [
              "Implement a data retention policy specifying storage durations for user data.",
              "Define a clear incident response playbook to handle GDPR 72-hour notifications.",
              "Perform regular training for staff dealing with personal data."
            ]
          };
        } else if (framework === "ISO27001") {
          mockRisk = {
            risk_score: 45, risk_level: "Medium",
            score_breakdown: { access_control: 85, incident_response: 60, data_retention: 70, encryption: 90 },
            executive_summary: { compliance_maturity: "Good compliance maturity with minor gaps in incident recovery logs.", strengths: ["AES-256 encryption for data at rest", "Role-Based Access Control"], weaknesses: ["Insufficient incident recovery documentation", "Vendor risk management gaps"], overall_risk: "Medium" },
            identified_gaps: [
              "Lack of formal ISO 27001 Annex A.15 supplier security controls.",
              "Annual disaster recovery test records are missing."
            ],
            recommendations: [
              "Create a vendor risk assessment process.",
              "Document disaster recovery test results and retain them for audits."
            ]
          };
        } else if (framework === "SOC2") {
          mockRisk = {
            risk_score: 75, risk_level: "High",
            score_breakdown: { access_control: 65, incident_response: 30, data_retention: 55, encryption: 70 },
            executive_summary: { compliance_maturity: "Weak security controls, particularly around incident management.", strengths: ["Standard user password policies", "Basic network firewalls"], weaknesses: ["No formal incident response plan", "Key management procedures missing"], overall_risk: "High" },
            identified_gaps: [
              "Access control lacks Multi-Factor Authentication (MFA) enforcement.",
              "No formal system logging and monitoring program.",
              "Incident response plans are unwritten and ad-hoc."
            ],
            recommendations: [
              "Enforce Multi-Factor Authentication for all production resources.",
              "Establish a centralized log aggregation system (SIEM).",
              "Formally write and distribute an Incident Response Plan."
            ]
          };
        } else { // HIPAA
          mockRisk = {
            risk_score: 55, risk_level: "Medium",
            score_breakdown: { access_control: 80, incident_response: 50, data_retention: 65, encryption: 75 },
            executive_summary: { compliance_maturity: "Moderate HIPAA Security Rule compliance; administrative safeguards are lacking.", strengths: ["Technical access controls are present", "Transit encryption is enabled"], weaknesses: ["Employee security training records are missing", "Data sanitization policies are undefined"], overall_risk: "Medium" },
            identified_gaps: [
              "No formal Business Associate Agreements (BAA) with third-party vendors.",
              "Data sanitization and media disposal policies are not defined."
            ],
            recommendations: [
              "Review and sign BAAs with all critical SaaS vendor partners.",
              "Establish a policy for secure disposal of media containing ePHI."
            ]
          };
        }
        setRiskReport({ ...mockRisk, document_id: docId, framework });
        
        // Mock Agent Coordination logs
        setTimelineLogs([
          { id: 1, source_agent: "PDFIngestionAgent", target_agent: "ComplianceAnalysisAgent", message: `Text extracted successfully and stored in Vector database. Handoff to Compliance QA.`, timestamp: new Date(Date.now() - 300000).toISOString() },
          { id: 2, source_agent: "ComplianceAnalysisAgent", target_agent: "RiskAssessmentAgent", message: `Semantic context mappings for ${framework} framework registered. Activating Risk Assessment Agent.`, timestamp: new Date(Date.now() - 200000).toISOString() },
          { id: 3, source_agent: "RiskAssessmentAgent", target_agent: "ReportGenerationAgent", message: `Risk score calculated: ${mockRisk.risk_score} (${mockRisk.risk_level}). Dispatching findings to Report Agent.`, timestamp: new Date(Date.now() - 100000).toISOString() },
          { id: 4, source_agent: "ReportGenerationAgent", target_agent: "System", message: `Compliance PDF report created successfully. Download available.`, timestamp: new Date().toISOString() }
        ]);
      }
    } catch (e) {
      showToast("Error performing risk assessment", "error");
    } finally {
      setLoading((prev) => ({ ...prev, risk: false }));
    }
  };

  useEffect(() => {
    if (selectedDocId) {
      loadRiskReport(selectedDocId);
    }
  }, [selectedDocId, isBackendConnected]);

  // Upload handler
  const handleUpload = async (e) => {
    e.preventDefault();
    if (!uploadFile) return;

    setLoading((prev) => ({ ...prev, upload: true }));
    setUploadStep(1); // Ingesting

    try {
      if (isBackendConnected) {
        const formData = new FormData();
        formData.append("file", uploadFile);
        formData.append("framework", uploadFramework);

        // Progress simulation
        const interval = setInterval(() => {
          setUploadStep((prev) => (prev < 3 ? prev + 1 : prev));
        }, 1200);

        const res = await fetch(`${API_BASE}/api/upload_document`, {
          method: "POST",
          body: formData
        });

        clearInterval(interval);
        
        if (res.ok) {
          setUploadStep(4); // Done
          showToast("Document uploaded and coordinated successfully!");
          await loadDocuments();
          await loadDashboardStats();
          await loadAuditLogs();
          
          // Select the new doc
          const docList = await (await fetch(`${API_BASE}/api/documents`)).json();
          if (docList && docList.length > 0) {
            setSelectedDocId(docList[0].id);
          }
        } else {
          setUploadStep(0);
          showToast("Upload failed", "error");
        }
      } else {
        // Mock upload workflow
        let step = 1;
        const interval = setInterval(() => {
          step += 1;
          setUploadStep(step);
          if (step === 4) {
            clearInterval(interval);
            const newId = documents.length + 1;
            const newDoc = {
              id: newId,
              filename: uploadFile.name,
              framework: uploadFramework,
              upload_time: new Date().toISOString(),
              total_pages: 10,
              chunks_count: 40,
              risk_score: 50,
              risk_level: "Medium"
            };
            setDocuments([newDoc, ...documents]);
            setSelectedDocId(newId);
            showToast("Document uploaded successfully (Mock Mode)!");
            setUploadStep(0);
            setUploadFile(null);
          }
        }, 1000);
      }
    } catch (err) {
      setUploadStep(0);
      showToast("Upload error occurred", "error");
    } finally {
      setLoading((prev) => ({ ...prev, upload: false }));
    }
  };

  // Ask QA Question
  const handleAskQuestion = async (e) => {
    e.preventDefault();
    if (!chatInput.trim()) return;

    const userMessage = chatInput;
    setChatInput("");

    // Append user message
    setChatHistory((prev) => ({
      ...prev,
      [selectedDocId]: [
        ...(prev[selectedDocId] || []),
        { sender: "user", text: userMessage }
      ]
    }));

    setLoading((prev) => ({ ...prev, chat: true }));

    try {
      if (isBackendConnected) {
        const res = await fetch(`${API_BASE}/api/ask_question`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ document_id: selectedDocId, question: userMessage })
        });
        const data = await res.json();
        
        // Append AI response
        setChatHistory((prev) => ({
          ...prev,
          [selectedDocId]: [
            ...(prev[selectedDocId] || []),
            { 
              sender: "ai", 
              text: data.answer, 
              sources: data.sources,
              confidence: data.confidence_score
            }
          ]
        }));
      } else {
        // Mock answer
        setTimeout(() => {
          setChatHistory((prev) => ({
            ...prev,
            [selectedDocId]: [
              ...(prev[selectedDocId] || []),
              {
                sender: "ai",
                text: `This is a mock response in offline mode. The document details access control policies. (To see a live compliance RAG answer, please set GEMINI_API_KEY).`,
                sources: [
                  { page: 2, chunk_id: 11, content_snippet: "All resources require dual authentication factor controls..." },
                  { page: 4, chunk_id: 25, content_snippet: "Incident levels are declared based on availability risks..." }
                ],
                confidence: 0.8
              }
            ]
          }));
        }, 800);
      }
    } catch (err) {
      showToast("Q&A search failed", "error");
    } finally {
      setLoading((prev) => ({ ...prev, chat: false }));
    }
  };

  // Compare Documents
  const handleCompare = async () => {
    if (compDocA === compDocB) {
      showToast("Please select two different documents to compare", "warning");
      return;
    }

    setLoading((prev) => ({ ...prev, compare: true }));

    try {
      if (isBackendConnected) {
        const res = await fetch(`${API_BASE}/api/compare_documents`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ doc_a_id: compDocA, doc_b_id: compDocB })
        });
        const data = await res.json();
        setCompResults(data);
        showToast("Document comparison completed!");
      } else {
        // Mock Comparison
        const docA = documents.find((d) => d.id === parseInt(compDocA));
        const docB = documents.find((d) => d.id === parseInt(compDocB));
        setTimeout(() => {
          setCompResults({
            doc_a_name: docA ? docA.filename : "Document A",
            doc_b_name: docB ? docB.filename : "Document B",
            similarities: [
              `Both documents describe fundamental access control procedures, requiring passwords and roles.`,
              `Both files specify that critical databases must be encrypted in transit using SSL/TLS protocols.`
            ],
            missing_controls: [
              `'${docA ? docA.filename : "Document A"}' lacks a defined incident classification scheme, which is fully specified in '${docB ? docB.filename : "Document B"}'.`,
              `'${docA ? docA.filename : "Document A"}' does not detail third-party vendor review timelines or security evaluation procedures.`,
              `No mention of annual disaster recovery tabletop simulations in '${docA ? docA.filename : "Document A"}'.`
            ],
            coverage_score: 67.5
          });
          showToast("Document comparison completed (Mock Mode)!");
        }, 1000);
      }
    } catch (err) {
      showToast("Comparison execution failed", "error");
    } finally {
      setLoading((prev) => ({ ...prev, compare: false }));
    }
  };

  // Trigger Report Download
  const handleDownloadReport = async (docId) => {
    showToast("Compiling PDF report...");
    try {
      if (isBackendConnected) {
        const res = await fetch(`${API_BASE}/api/generate_report?document_id=${docId}`, {
          method: "POST"
        });
        const data = await res.json();
        if (data.status === "success" || data.pdf_path) {
          window.open(`${API_BASE}${data.pdf_path || `/static/reports/compliance_report_${docId}.pdf`}`);
          showToast("PDF report downloaded!");
        } else {
          showToast("Failed to compile PDF", "error");
        }
      } else {
        // Simulate download
        showToast("PDF report compilation complete (Mock File download)!");
        window.open("https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf");
      }
    } catch (e) {
      showToast("Error downloading report", "error");
    }
  };

  // Visual Theme Effect
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add("dark");
    } else {
      document.documentElement.classList.remove("dark");
    }
  }, [darkMode]);

  // Chart Mappings
  const getRiskDistData = () => {
    const counts = { Low: 0, Medium: 0, High: 0 };
    documents.forEach((d) => {
      if (d.risk_level === "High") counts.High += 1;
      else if (d.risk_level === "Medium") counts.Medium += 1;
      else counts.Low += 1;
    });
    return [
      { name: "Low Risk", value: counts.Low, color: "#10B981" },
      { name: "Medium Risk", value: counts.Medium, color: "#F97316" },
      { name: "High Risk", value: counts.High, color: "#EF4444" }
    ];
  };

  const getFrameworkCoverageData = () => {
    // Collect average compliance score (100 - risk_score) by framework
    const frameworks = { SOC2: [], ISO27001: [], GDPR: [], HIPAA: [] };
    documents.forEach((d) => {
      if (frameworks[d.framework] !== undefined && d.risk_score !== null) {
        frameworks[d.framework].push(100 - d.risk_score);
      }
    });
    return Object.keys(frameworks).map((key) => {
      const arr = frameworks[key];
      const avg = arr.length > 0 ? arr.reduce((a, b) => a + b, 0) / arr.length : 50;
      return { framework: key, "Maturity Score": Math.round(avg) };
    });
  };

  const getGapCategoriesData = () => {
    if (riskReport && riskReport.score_breakdown) {
      const sb = riskReport.score_breakdown;
      return [
        { name: "Access Control", score: sb.access_control, color: "#3B82F6" },
        { name: "Incident Response", score: sb.incident_response, color: "#EF4444" },
        { name: "Data Retention", score: sb.data_retention, color: "#F59E0B" },
        { name: "Encryption", score: sb.encryption, color: "#10B981" }
      ];
    }
    return [
      { name: "Access Control", score: 80, color: "#3B82F6" },
      { name: "Incident Response", score: 55, color: "#EF4444" },
      { name: "Data Retention", score: 40, color: "#F59E0B" },
      { name: "Encryption", score: 85, color: "#10B981" }
    ];
  };

  return (
    <div className={`min-h-screen flex ${darkMode ? "bg-darkbg text-slate-100" : "bg-slate-50 text-slate-800"}`}>
      
      {/* Toast Overlay */}
      <div className="fixed top-4 right-4 z-50 flex flex-col gap-2 pointer-events-none">
        {toasts.map((toast) => (
          <div
            key={toast.id}
            className={`flex items-center gap-3 px-4 py-3 rounded-lg shadow-lg pointer-events-auto border transition-transform animate-bounce ${
              toast.type === "error"
                ? "bg-red-900/90 text-red-100 border-red-700"
                : toast.type === "warning"
                ? "bg-amber-900/90 text-amber-100 border-amber-700"
                : "bg-slate-800/95 text-slate-100 border-brand-800"
            }`}
          >
            {toast.type === "error" ? <AlertTriangle className="w-5 h-5 text-red-400" /> : <CheckCircle className="w-5 h-5 text-emerald-400" />}
            <span className="text-sm font-medium">{toast.message}</span>
          </div>
        ))}
      </div>

      {/* SIDEBAR */}
      <aside className={`w-64 border-r flex flex-col justify-between ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
        <div>
          {/* Logo */}
          <div className="p-6 border-b flex items-center gap-3 border-inherit">
            <div className="bg-brand-600 p-2 rounded-lg text-white">
              <ShieldAlert className="w-6 h-6" />
            </div>
            <div>
              <h1 className="font-bold text-lg leading-tight tracking-tight">Compliance.AI</h1>
              <p className="text-[10px] text-slate-500 font-medium">MULTI-AGENT ANALYZER</p>
            </div>
          </div>

          {/* Navigation Links */}
          <nav className="p-4 flex flex-col gap-1.5">
            {[
              { id: "dashboard", label: "Overview Dashboard", icon: LayoutDashboard },
              { id: "upload", label: "Upload Portal", icon: UploadCloud },
              { id: "chat", label: "Chat Assistant", icon: MessageSquare },
              { id: "risk", label: "Risk Assessment", icon: ShieldAlert },
              { id: "compare", label: "Document Compare", icon: GitCompare },
              { id: "audit", label: "Audit Logs", icon: FileText }
            ].map((item) => {
              const Icon = item.icon;
              const isActive = activeTab === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => setActiveTab(item.id)}
                  className={`w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                    isActive
                      ? "bg-brand-600 text-white shadow-sm"
                      : darkMode
                      ? "text-slate-400 hover:text-slate-100 hover:bg-slate-800"
                      : "text-slate-600 hover:text-slate-900 hover:bg-slate-100"
                  }`}
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </button>
              );
            })}
          </nav>
        </div>

        {/* Sidebar Footer */}
        <div className="p-4 border-t border-inherit flex flex-col gap-3">
          {/* Connection Status indicator */}
          <div className="flex items-center justify-between text-xs px-2">
            <span className="text-slate-500">Service Core:</span>
            <div className="flex items-center gap-1.5 font-semibold">
              <span className={`w-2.5 h-2.5 rounded-full ${isBackendConnected ? "bg-emerald-500" : "bg-amber-500 animate-pulse"}`} />
              <span className={isBackendConnected ? "text-emerald-500" : "text-amber-500"}>
                {isBackendConnected ? "CONNECTED" : "OFFLINE DEMO"}
              </span>
            </div>
          </div>

          {/* Theme Switcher */}
          <button
            onClick={() => setDarkMode(!darkMode)}
            className={`flex items-center justify-between p-2.5 rounded-lg border text-sm font-medium transition-colors ${
              darkMode ? "bg-slate-800 border-darkbg-border hover:bg-slate-700" : "bg-slate-50 border-slate-200 hover:bg-slate-100"
            }`}
          >
            <span className="flex items-center gap-2">
              {darkMode ? <Moon className="w-4 h-4" /> : <Sun className="w-4 h-4" />}
              {darkMode ? "Dark Theme" : "Light Theme"}
            </span>
            <span className="text-[10px] bg-slate-500/20 px-2 py-0.5 rounded text-slate-400">Ctrl+T</span>
          </button>
        </div>
      </aside>

      {/* MAIN CONTENT AREA */}
      <main className="flex-1 flex flex-col overflow-y-auto">
        {/* Header bar */}
        <header className={`p-4 border-b flex items-center justify-between ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
          <div className="flex items-center gap-4">
            <span className="text-sm font-semibold tracking-wider uppercase text-brand-600">
              Enterprise Compliance Suite
            </span>
            {activeTab !== "upload" && documents.length > 0 && (
              <div className="flex items-center gap-2">
                <span className="text-xs text-slate-500">Active Document:</span>
                <select
                  value={selectedDocId}
                  onChange={(e) => setSelectedDocId(parseInt(e.target.value))}
                  className={`text-xs font-semibold py-1 px-3 rounded-lg border ${
                    darkMode ? "bg-slate-800 border-darkbg-border text-slate-100" : "bg-slate-50 border-slate-200 text-slate-800"
                  }`}
                >
                  {documents.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.filename} ({d.framework})
                    </option>
                  ))}
                </select>
              </div>
            )}
          </div>
          
          <div className="flex items-center gap-4">
            <div className="text-xs text-right hidden md:block">
              <p className="font-semibold">{isBackendConnected ? "Standard Core Engine" : "Local Mock Engine"}</p>
              <p className="text-slate-500">FastAPI / Gemini RAG</p>
            </div>
            <button
              onClick={() => handleDownloadReport(selectedDocId)}
              className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-white py-1.5 px-4 rounded-lg text-xs font-semibold shadow-sm transition-colors"
            >
              <Download className="w-3.5 h-3.5" />
              Download Audit PDF
            </button>
          </div>
        </header>

        {/* View Router */}
        <div className="p-6 flex-1 flex flex-col gap-6">
          
          {/* DASHBOARD TAB */}
          {activeTab === "dashboard" && (
            <div className="flex flex-col gap-6">
              {/* KPI Cards */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
                {[
                  { label: "Uploaded Documents", value: dashboardStats.total_documents, note: "PDF Compliance files", color: "border-blue-500" },
                  { label: "Average Risk Score", value: `${Math.round(dashboardStats.avg_risk_score)} / 100`, note: "Target: < 30 (Low)", color: "border-red-500" },
                  { label: "Critical Gaps", value: dashboardStats.critical_gaps_count, note: "Require remediation", color: "border-amber-500" },
                  { label: "Compliance Coverage", value: `${dashboardStats.compliance_coverage}%`, note: "Average controls presence", color: "border-emerald-500" }
                ].map((kpi, idx) => (
                  <div
                    key={idx}
                    className={`p-6 rounded-xl border-l-4 shadow-sm flex flex-col gap-2 ${
                      darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"
                    } ${kpi.color}`}
                  >
                    <span className="text-xs font-semibold text-slate-500 uppercase">{kpi.label}</span>
                    <span className="text-3xl font-bold font-serif">{kpi.value}</span>
                    <span className="text-[11px] text-slate-400">{kpi.note}</span>
                  </div>
                ))}
              </div>

              {/* Charts grid */}
              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                {/* Risk Distribution (Pie) */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-4">Risk Level Distribution</h3>
                  <div className="h-64 flex items-center justify-center">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={getRiskDistData()}
                          cx="50%"
                          cy="50%"
                          innerRadius={60}
                          outerRadius={80}
                          paddingAngle={5}
                          dataKey="value"
                        >
                          {getRiskDistData().map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip />
                        <Legend verticalAlign="bottom" height={36} />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Framework Coverage (Bar) */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-4">Framework Control Coverage (%)</h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={getFrameworkCoverageData()}>
                        <XAxis dataKey="framework" stroke={darkMode ? "#94A3B8" : "#64748B"} />
                        <YAxis domain={[0, 100]} stroke={darkMode ? "#94A3B8" : "#64748B"} />
                        <Tooltip />
                        <Bar dataKey="Maturity Score" fill="#059669" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Gap Categories (Horizontal Bar / Radar simulation) */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-4">Domain Compliance Breakdown</h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={getGapCategoriesData()} layout="vertical">
                        <XAxis type="number" domain={[0, 100]} stroke={darkMode ? "#94A3B8" : "#64748B"} />
                        <YAxis type="category" dataKey="name" width={110} stroke={darkMode ? "#94A3B8" : "#64748B"} />
                        <Tooltip />
                        <Bar dataKey="score" fill="#3B82F6" radius={[0, 4, 4, 0]}>
                          {getGapCategoriesData().map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* Recent Activity Section */}
              <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                <h3 className="font-bold text-sm mb-4">Recent Audit Actions (Audit Trail)</h3>
                <div className="flex flex-col gap-3">
                  {dashboardStats.recent_activity.map((act) => (
                    <div key={act.id} className="flex items-start justify-between border-b pb-3 border-inherit last:border-0 last:pb-0">
                      <div className="flex gap-3">
                        <div className="bg-slate-500/20 p-2 rounded text-slate-400">
                          <FileText className="w-4 h-4 text-brand-600" />
                        </div>
                        <div>
                          <p className="text-xs font-bold">{act.action}</p>
                          <p className="text-xs text-slate-500">{act.details}</p>
                        </div>
                      </div>
                      <span className="text-[10px] text-slate-500">
                        {new Date(act.timestamp).toLocaleTimeString()}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {/* UPLOAD PORTAL TAB */}
          {activeTab === "upload" && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Left Form */}
              <div className="lg:col-span-1 flex flex-col gap-6">
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-4">Upload Audit Document</h3>
                  <form onSubmit={handleUpload} className="flex flex-col gap-4">
                    
                    {/* Drag-drop zone */}
                    <div className="border-2 border-dashed rounded-lg p-6 flex flex-col items-center justify-center gap-3 border-inherit hover:border-brand-500 transition-colors relative">
                      <UploadCloud className="w-10 h-10 text-slate-400" />
                      <div className="text-center">
                        <span className="text-xs font-semibold block">Drag & Drop PDF here</span>
                        <span className="text-[10px] text-slate-500">or click to browse local files</span>
                      </div>
                      <input
                        type="file"
                        accept=".pdf"
                        onChange={(e) => setUploadFile(e.target.files[0])}
                        className="absolute inset-0 opacity-0 cursor-pointer"
                      />
                    </div>

                    {uploadFile && (
                      <div className="p-3 rounded-lg bg-emerald-950/20 border border-emerald-800 text-xs flex justify-between items-center">
                        <span className="font-semibold truncate">{uploadFile.name}</span>
                        <button type="button" onClick={() => setUploadFile(null)}>
                          <X className="w-4 h-4 text-slate-400 hover:text-white" />
                        </button>
                      </div>
                    )}

                    {/* Framework Selector */}
                    <div className="flex flex-col gap-1.5">
                      <label className="text-xs text-slate-500 font-semibold">TARGET COMPLIANCE STANDARD</label>
                      <select
                        value={uploadFramework}
                        onChange={(e) => setUploadFramework(e.target.value)}
                        className={`w-full text-xs font-semibold py-2 px-3 rounded-lg border ${
                          darkMode ? "bg-slate-800 border-darkbg-border text-slate-100" : "bg-slate-50 border-slate-200 text-slate-800"
                        }`}
                      >
                        <option value="SOC2">SOC2 (Trust Services Criteria)</option>
                        <option value="ISO27001">ISO 27001 (Information Security)</option>
                        <option value="GDPR">GDPR (General Data Protection)</option>
                        <option value="HIPAA">HIPAA (Healthcare Security Rule)</option>
                      </select>
                    </div>

                    <button
                      type="submit"
                      disabled={!uploadFile || loading.upload}
                      className="w-full bg-brand-600 hover:bg-brand-700 text-white font-semibold py-2 rounded-lg text-xs flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
                    >
                      {loading.upload ? <Loader className="w-4 h-4 animate-spin" /> : <UploadCloud className="w-4 h-4" />}
                      Start Coordinator Pipeline
                    </button>
                  </form>
                </div>

                {/* Agent Coord Stepper (Visible during uploads) */}
                {uploadStep > 0 && (
                  <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                    <h3 className="font-bold text-sm mb-4">A2A Pipeline Status</h3>
                    <div className="flex flex-col gap-4">
                      {[
                        { step: 1, label: "PDF Ingestion Agent", desc: "Extracting pages & generating embeddings" },
                        { step: 2, label: "Compliance Analysis Agent", desc: "Verifying semantic index mappings" },
                        { step: 3, label: "Risk Assessment Agent", desc: "Auditing compliance control parameters" },
                        { step: 4, label: "Report Generation Agent", desc: "Formatting ReportLab PDF" }
                      ].map((s) => {
                        const isDone = uploadStep > s.step;
                        const isCurrent = uploadStep === s.step;
                        return (
                          <div key={s.step} className="flex gap-3">
                            <div className="flex flex-col items-center">
                              <div
                                className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                                  isDone
                                    ? "bg-emerald-600 text-white"
                                    : isCurrent
                                    ? "bg-blue-600 text-white animate-pulse"
                                    : "bg-slate-700 text-slate-400"
                                }`}
                              >
                                {isDone ? "✓" : s.step}
                              </div>
                              {s.step < 4 && <div className="w-0.5 h-8 bg-slate-700 mt-1" />}
                            </div>
                            <div>
                              <p className={`text-xs font-bold ${isCurrent ? "text-blue-400" : isDone ? "text-slate-300" : "text-slate-500"}`}>{s.label}</p>
                              <p className="text-[10px] text-slate-500">{s.desc}</p>
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              {/* Right Files list */}
              <div className="lg:col-span-2 flex flex-col gap-6">
                <div className={`p-6 rounded-xl border shadow-sm flex-1 ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-4">Document Vault</h3>
                  
                  <div className="overflow-x-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-inherit text-slate-500">
                          <th className="pb-3">DOCUMENT NAME</th>
                          <th className="pb-3">FRAMEWORK</th>
                          <th className="pb-3 text-center">PAGES</th>
                          <th className="pb-3 text-center">CHUNKS</th>
                          <th className="pb-3">RISK SCORE</th>
                          <th className="pb-3 text-right">ACTION</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800">
                        {documents.map((doc) => (
                          <tr key={doc.id} className="hover:bg-slate-800/10">
                            <td className="py-3 font-semibold truncate max-w-xs">{doc.filename}</td>
                            <td className="py-3">
                              <span className="bg-brand-950/40 border border-brand-800 text-[10px] py-0.5 px-2 rounded-full font-bold">
                                {doc.framework}
                              </span>
                            </td>
                            <td className="py-3 text-center">{doc.total_pages}</td>
                            <td className="py-3 text-center">{doc.chunks_count}</td>
                            <td className="py-3">
                              <span
                                className={`font-bold ${
                                  doc.risk_level === "High" ? "text-red-500" : "text-amber-500"
                                }`}
                              >
                                {doc.risk_score} ({doc.risk_level})
                              </span>
                            </td>
                            <td className="py-3 text-right">
                              <button
                                onClick={() => handleDownloadReport(doc.id)}
                                className="text-brand-500 hover:text-brand-400 font-semibold flex items-center gap-1 justify-end ml-auto"
                              >
                                <Download className="w-3.5 h-3.5" /> PDF
                              </button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* CHAT ASSISTANT TAB */}
          {activeTab === "chat" && (
            <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 flex-1 h-[calc(100vh-180px)]">
              
              {/* Left Selector */}
              <div className={`p-4 rounded-xl border flex flex-col gap-4 lg:col-span-1 overflow-y-auto ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                <h3 className="font-bold text-xs text-slate-500 uppercase">Select Document Context</h3>
                <div className="flex flex-col gap-2">
                  {documents.map((d) => (
                    <button
                      key={d.id}
                      onClick={() => setSelectedDocId(d.id)}
                      className={`p-3 rounded-lg border text-left flex flex-col gap-1 transition-all ${
                        selectedDocId === d.id
                          ? "bg-slate-800 border-brand-600 shadow-sm"
                          : "border-slate-800 hover:bg-slate-800/20"
                      }`}
                    >
                      <span className="text-xs font-semibold truncate block w-full">{d.filename}</span>
                      <span className="text-[10px] text-slate-500 font-bold uppercase">{d.framework}</span>
                    </button>
                  ))}
                </div>

                <div className="border-t border-slate-800 pt-4 mt-auto">
                  <h4 className="text-xs font-semibold text-slate-500 mb-2">PROMPT SUGGESTIONS</h4>
                  <div className="flex flex-col gap-1.5">
                    {[
                      "What is the password policy?",
                      "Are logs reviewed quarterly?",
                      "How is incident response handled?",
                      "Describe encryption requirements."
                    ].map((sug, idx) => (
                      <button
                        key={idx}
                        onClick={() => setChatInput(sug)}
                        className="text-left text-[11px] hover:text-brand-400 font-medium leading-relaxed truncate"
                      >
                        • {sug}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* Right Chat Panel */}
              <div className={`lg:col-span-3 flex flex-col rounded-xl border overflow-hidden ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                
                {/* Chat Header */}
                <div className="p-4 border-b border-inherit bg-slate-800/20 flex justify-between items-center">
                  <div>
                    <h3 className="text-sm font-bold truncate max-w-md">
                      {documents.find((d) => d.id === selectedDocId)?.filename || "Select a document"}
                    </h3>
                    <p className="text-[10px] text-slate-500 font-semibold uppercase">
                      STANDARDS: {documents.find((d) => d.id === selectedDocId)?.framework || "SOC2"}
                    </p>
                  </div>
                  
                  {chatHistory[selectedDocId] && chatHistory[selectedDocId].slice(-1)[0]?.confidence !== undefined && (
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] text-slate-500 font-bold uppercase">CONFIDENCE:</span>
                      <div className="w-16 bg-slate-800 rounded-full h-1.5 overflow-hidden">
                        <div
                          className="bg-emerald-500 h-full"
                          style={{ width: `${(chatHistory[selectedDocId].slice(-1)[0].confidence) * 100}%` }}
                        />
                      </div>
                      <span className="text-[10px] font-bold text-emerald-500">
                        {Math.round((chatHistory[selectedDocId].slice(-1)[0].confidence) * 100)}%
                      </span>
                    </div>
                  )}
                </div>

                {/* Messages Body */}
                <div className="flex-1 p-4 overflow-y-auto flex flex-col gap-4">
                  {(chatHistory[selectedDocId] || []).map((msg, idx) => (
                    <div
                      key={idx}
                      className={`flex flex-col gap-2 max-w-[80%] ${msg.sender === "user" ? "ml-auto" : "mr-auto"}`}
                    >
                      <div
                        className={`p-3 rounded-lg text-xs leading-relaxed ${
                          msg.sender === "user"
                            ? "bg-brand-600 text-white rounded-br-none"
                            : darkMode
                            ? "bg-slate-800 text-slate-100 rounded-bl-none border border-slate-700"
                            : "bg-slate-100 text-slate-800 rounded-bl-none border border-slate-200"
                        }`}
                      >
                        {msg.text}
                      </div>

                      {/* Display Citations */}
                      {msg.sources && msg.sources.length > 0 && (
                        <div className="flex flex-wrap gap-1.5 items-center">
                          <span className="text-[9px] text-slate-500 font-bold uppercase">Sources Cited:</span>
                          {msg.sources.map((s, sidx) => (
                            <div
                              key={sidx}
                              title={s.content_snippet}
                              className="bg-slate-500/20 text-[9px] font-bold px-2 py-0.5 rounded text-brand-400 border border-slate-700 cursor-help"
                            >
                              Page {s.page}, Chunk {s.chunk_id}
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                  {loading.chat && (
                    <div className="flex items-center gap-2 text-xs text-slate-500 mr-auto">
                      <Loader className="w-4 h-4 animate-spin text-brand-600" />
                      Retrieving contexts & formulating response...
                    </div>
                  )}
                </div>

                {/* Input panel */}
                <form onSubmit={handleAskQuestion} className="p-3 border-t border-inherit bg-slate-800/10 flex gap-2">
                  <input
                    type="text"
                    placeholder="Ask a compliance question..."
                    value={chatInput}
                    onChange={(e) => setChatInput(e.target.value)}
                    className={`flex-1 text-xs py-2 px-3 rounded-lg border focus:outline-none focus:border-brand-600 ${
                      darkMode ? "bg-slate-900 border-darkbg-border text-slate-100" : "bg-slate-50 border-slate-200 text-slate-800"
                    }`}
                  />
                  <button
                    type="submit"
                    disabled={loading.chat || !chatInput.trim()}
                    className="bg-brand-600 hover:bg-brand-700 text-white py-2 px-4 rounded-lg text-xs font-semibold flex items-center gap-1 transition-colors disabled:opacity-50"
                  >
                    <Send className="w-3.5 h-3.5" /> Send
                  </button>
                </form>
              </div>
            </div>
          )}

          {/* RISK ASSESSMENT TAB */}
          {activeTab === "risk" && riskReport && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              
              {/* Left Overview & Dials */}
              <div className="flex flex-col gap-6 lg:col-span-1">
                {/* Score circular Dial card */}
                <div className={`p-6 rounded-xl border shadow-sm flex flex-col items-center gap-4 text-center ${
                  darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"
                }`}>
                  <h3 className="font-bold text-sm text-slate-400">Compliance Risk Score</h3>
                  
                  {/* Gauge */}
                  <div className="relative w-36 h-36 flex items-center justify-center">
                    <svg className="w-full h-full transform -rotate-90">
                      <circle
                        cx="72"
                        cy="72"
                        r="60"
                        className="stroke-slate-800"
                        strokeWidth="10"
                        fill="transparent"
                      />
                      <circle
                        cx="72"
                        cy="72"
                        r="60"
                        className={`${
                          riskReport.risk_level === "High"
                            ? "stroke-red-500"
                            : riskReport.risk_level === "Medium"
                            ? "stroke-orange-500"
                            : "stroke-emerald-500"
                        }`}
                        strokeWidth="10"
                        fill="transparent"
                        strokeDasharray={2 * Math.PI * 60}
                        strokeDashoffset={2 * Math.PI * 60 * (1 - riskReport.risk_score / 100)}
                        strokeLinecap="round"
                      />
                    </svg>
                    <div className="absolute flex flex-col justify-center items-center">
                      <span className="text-3xl font-bold font-serif">{riskReport.risk_score}</span>
                      <span className="text-[10px] text-slate-500 font-bold uppercase">SCORE</span>
                    </div>
                  </div>

                  <div>
                    <span
                      className={`text-sm font-extrabold uppercase py-1 px-4 rounded-full ${
                        riskReport.risk_level === "High"
                          ? "bg-red-950/40 text-red-400 border border-red-800"
                          : riskReport.risk_level === "Medium"
                          ? "bg-orange-950/40 text-orange-400 border border-orange-800"
                          : "bg-emerald-950/40 text-emerald-400 border border-emerald-800"
                      }`}
                    >
                      {riskReport.risk_level} Risk Level
                    </span>
                  </div>
                </div>

                {/* Score Breakdown (Radial Bar / Bar Chart) */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-4">Control Maturity breakdown</h3>
                  <div className="h-64">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={getGapCategoriesData()} layout="vertical">
                        <XAxis type="number" domain={[0, 100]} stroke={darkMode ? "#94A3B8" : "#64748B"} />
                        <YAxis type="category" dataKey="name" width={110} stroke={darkMode ? "#94A3B8" : "#64748B"} />
                        <Tooltip />
                        <Bar dataKey="score" fill="#3B82F6" radius={[0, 4, 4, 0]}>
                          {getGapCategoriesData().map((entry, index) => (
                            <Cell key={`cell-${index}`} fill={entry.color} />
                          ))}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              {/* Middle & Right Executive breakdown & Gaps */}
              <div className="lg:col-span-2 flex flex-col gap-6">
                {/* Executive Summary Card */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-3">Executive Summary</h3>
                  <p className="text-xs leading-relaxed text-slate-400 mb-4">
                    {riskReport.executive_summary?.compliance_maturity || "No summary compiled."}
                  </p>

                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-emerald-950/10 border border-emerald-900/30">
                      <span className="text-[10px] font-bold text-emerald-500 uppercase block mb-1">Strengths</span>
                      <ul className="text-xs flex flex-col gap-1 list-disc list-inside">
                        {riskReport.executive_summary?.strengths?.map((st, i) => (
                          <li key={i}>{st}</li>
                        )) || <li>No noted strengths.</li>}
                      </ul>
                    </div>
                    
                    <div className="p-4 rounded-lg bg-red-950/10 border border-red-900/30">
                      <span className="text-[10px] font-bold text-red-500 uppercase block mb-1">Weaknesses</span>
                      <ul className="text-xs flex flex-col gap-1 list-disc list-inside">
                        {riskReport.executive_summary?.weaknesses?.map((wk, i) => (
                          <li key={i}>{wk}</li>
                        )) || <li>No noted weaknesses.</li>}
                      </ul>
                    </div>
                  </div>
                </div>

                {/* Identified Gaps list with checkmarks */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-3">Identified Gaps Checklist</h3>
                  <div className="flex flex-col gap-2">
                    {riskReport.identified_gaps?.map((gap, i) => (
                      <div key={i} className="flex items-start gap-3 p-2.5 rounded-lg bg-slate-800/10 border border-slate-800">
                        <input type="checkbox" className="mt-1" />
                        <span className="text-xs font-medium leading-relaxed">{gap}</span>
                      </div>
                    )) || <span className="text-xs text-slate-500">No gaps detected.</span>}
                  </div>
                </div>

                {/* Recommendations */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-3">Actionable Audit Recommendations</h3>
                  <div className="flex flex-col gap-3">
                    {riskReport.recommendations?.map((rec, i) => (
                      <div key={i} className="flex gap-3 items-start">
                        <div className="bg-brand-950 text-brand-400 font-bold p-1 rounded text-xs w-6 h-6 flex items-center justify-center shrink-0">
                          {i + 1}
                        </div>
                        <p className="text-xs leading-relaxed">{rec}</p>
                      </div>
                    )) || <span className="text-xs text-slate-500">No actions required.</span>}
                  </div>
                </div>

                {/* A2A Communication Timeline */}
                <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                  <h3 className="font-bold text-sm mb-4">Agent Coordinator Communication Timeline</h3>
                  <div className="flex flex-col gap-4 relative pl-4 before:absolute before:left-2 before:top-2 before:bottom-2 before:w-0.5 before:bg-slate-700">
                    {timelineLogs.map((log, idx) => (
                      <div key={log.id || idx} className="relative">
                        <div className="absolute -left-[22px] top-1.5 w-3.5 h-3.5 rounded-full bg-brand-600 border-2 border-slate-900" />
                        <div className="flex flex-col gap-1">
                          <div className="flex justify-between items-center text-xs">
                            <span className="font-bold text-brand-400">{log.source_agent} → {log.target_agent}</span>
                            <span className="text-[10px] text-slate-500">{new Date(log.timestamp).toLocaleTimeString()}</span>
                          </div>
                          <p className="text-[11px] text-slate-400 leading-normal">{log.message}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* DOCUMENT COMPARISON TAB */}
          {activeTab === "compare" && (
            <div className="flex flex-col gap-6">
              
              {/* Document selects */}
              <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                <h3 className="font-bold text-sm mb-4">Side-by-Side Policy Alignment comparison</h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-end">
                  
                  {/* Select Doc A */}
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs text-slate-500 font-semibold uppercase">Document A (Draft / Policy)</label>
                    <select
                      value={compDocA}
                      onChange={(e) => setCompDocA(parseInt(e.target.value))}
                      className={`text-xs font-semibold py-2 px-3 rounded-lg border ${
                        darkMode ? "bg-slate-800 border-darkbg-border text-slate-100" : "bg-slate-50 border-slate-200 text-slate-800"
                      }`}
                    >
                      {documents.map((d) => (
                        <option key={d.id} value={d.id}>{d.filename}</option>
                      ))}
                    </select>
                  </div>

                  {/* Select Doc B */}
                  <div className="flex flex-col gap-1.5">
                    <label className="text-xs text-slate-500 font-semibold uppercase">Document B (Reference standard)</label>
                    <select
                      value={compDocB}
                      onChange={(e) => setCompDocB(parseInt(e.target.value))}
                      className={`text-xs font-semibold py-2 px-3 rounded-lg border ${
                        darkMode ? "bg-slate-800 border-darkbg-border text-slate-100" : "bg-slate-50 border-slate-200 text-slate-800"
                      }`}
                    >
                      {documents.map((d) => (
                        <option key={d.id} value={d.id}>{d.filename}</option>
                      ))}
                    </select>
                  </div>

                  <button
                    onClick={handleCompare}
                    disabled={loading.compare}
                    className="bg-brand-600 hover:bg-brand-700 text-white font-semibold py-2 px-6 rounded-lg text-xs flex items-center justify-center gap-2 transition-colors disabled:opacity-50"
                  >
                    {loading.compare ? <Loader className="w-4 h-4 animate-spin" /> : <GitCompare className="w-4 h-4" />}
                    Run Comparison Audit
                  </button>
                </div>
              </div>

              {/* Comparison Results */}
              {compResults && (
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-fade-in">
                  
                  {/* Circle Coverage */}
                  <div className={`p-6 rounded-xl border shadow-sm flex flex-col items-center justify-center gap-4 text-center lg:col-span-1 ${
                    darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"
                  }`}>
                    <h3 className="font-bold text-sm text-slate-400">Compliance Mapping Alignment</h3>
                    
                    {/* Gauge */}
                    <div className="relative w-40 h-40 flex items-center justify-center">
                      <svg className="w-full h-full transform -rotate-90">
                        <circle cx="80" cy="80" r="70" className="stroke-slate-800" strokeWidth="12" fill="transparent" />
                        <circle
                          cx="80"
                          cy="80"
                          r="70"
                          className="stroke-emerald-500"
                          strokeWidth="12"
                          fill="transparent"
                          strokeDasharray={2 * Math.PI * 70}
                          strokeDashoffset={2 * Math.PI * 70 * (1 - compResults.coverage_score / 100)}
                          strokeLinecap="round"
                        />
                      </svg>
                      <div className="absolute flex flex-col justify-center items-center">
                        <span className="text-4xl font-extrabold font-serif">{compResults.coverage_score}%</span>
                        <span className="text-[10px] text-slate-500 font-bold uppercase">ALIGNMENT</span>
                      </div>
                    </div>
                  </div>

                  {/* Detailed Differences List */}
                  <div className="lg:col-span-2 flex flex-col gap-6">
                    {/* Similarities */}
                    <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                      <span className="text-[10px] font-bold text-emerald-500 uppercase block mb-3">Present / Shared Controls</span>
                      <div className="flex flex-col gap-2.5">
                        {compResults.similarities && compResults.similarities.map((sim, i) => (
                          <div key={i} className="flex gap-2.5 items-start text-xs">
                            <CheckCircle className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                            <p className="leading-relaxed">{sim}</p>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Gaps / Differences */}
                    <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
                      <span className="text-[10px] font-bold text-red-500 uppercase block mb-3">Missing Requirements in Doc A</span>
                      <div className="flex flex-col gap-2.5">
                        {compResults.missing_controls && compResults.missing_controls.map((mis, i) => (
                          <div key={i} className="flex gap-2.5 items-start text-xs">
                            <X className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
                            <p className="leading-relaxed">{mis}</p>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>
              )}
            </div>
          )}

          {/* AUDIT LOGS TAB */}
          {activeTab === "audit" && (
            <div className={`p-6 rounded-xl border shadow-sm ${darkMode ? "bg-darkbg-card border-darkbg-border" : "bg-white border-slate-200"}`}>
              <div className="flex justify-between items-center mb-6">
                <div>
                  <h3 className="font-bold text-sm">System Audit Trail Viewer</h3>
                  <p className="text-xs text-slate-500">Exposing BigQuery MCP database actions</p>
                </div>
                <button
                  onClick={loadAuditLogs}
                  className="bg-slate-800 hover:bg-slate-700 text-white font-semibold py-1.5 px-4 border border-darkbg-border rounded-lg text-xs"
                >
                  Refresh Logs
                </button>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs divide-y divide-slate-800">
                  <thead>
                    <tr className="text-slate-500 font-semibold border-b border-inherit">
                      <th className="pb-3 w-16">EVENT ID</th>
                      <th className="pb-3 w-40">TIMESTAMP</th>
                      <th className="pb-3 w-44">ACTION</th>
                      <th className="pb-3">DETAILS SUMMARY</th>
                      <th className="pb-3 text-right">DOC ID</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800">
                    {auditLogs.length > 0 ? (
                      auditLogs.map((log) => (
                        <tr key={log.id} className="hover:bg-slate-800/10">
                          <td className="py-3 text-slate-500 font-mono">#{log.id}</td>
                          <td className="py-3 text-slate-400">{new Date(log.timestamp).toLocaleString()}</td>
                          <td className="py-3">
                            <span className="bg-slate-500/20 text-[10px] font-bold py-0.5 px-2 rounded border border-slate-700">
                              {log.action}
                            </span>
                          </td>
                          <td className="py-3 font-medium">{log.details}</td>
                          <td className="py-3 text-right font-mono text-slate-500">
                            {log.document_id ? `#${log.document_id}` : "-"}
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan="5" className="py-6 text-center text-slate-500">
                          No audit events recorded. Upload a document to start recording logs.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
