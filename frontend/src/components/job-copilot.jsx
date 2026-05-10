"use client";
import { useState, useEffect, useRef } from "react";
import { analyzeJob, listBaseCVs, createBaseCV, listApplications, getApplication } from "@/lib/api";

const DEFAULT_CV = `YOUR NAME
Your Title | Your Specialty
City, Country | your@email.com | linkedin.com/in/yourprofile | github.com/yourhandle

Write a 3-4 sentence summary of your professional background here.

WORK EXPERIENCE

JOB TITLE | Company Name | Start Date – End Date
- Accomplishment with measurable result
- Accomplishment with measurable result

CORE SKILLS
- Skill category: skill 1, skill 2, skill 3

EDUCATION
- Degree, Institution`;

const I18N = {
  es: {
    appName: "Job Copilot",
    subtitle: "Personal · Agustina Ricaldoni",
    nav: { analyze: "Analizar", history: "Historial", cvBase: "CV Base" },
    urlLabel: "URL del Job",
    urlHint: "Opcional, pero recomendado: queda guardado en tu repositorio para revisar antes de la entrevista",
    urlPlaceholder: "https://linkedin.com/jobs/...",
    jdLabel: "Job Description",
    jdPlaceholder: "Pegá acá el texto completo del job description...",
    chars: "caracteres",
    analyzing: "Analizando...",
    analyze: "Analizar →",
    error: "Error al procesar. Intentá de nuevo.",
    tabs: { fit: "Análisis de Fit", cv: "CV Ajustado", cover: "Carta" },
    insufficientTitle: "Información insuficiente",
    insufficientDesc: "El job description no tiene suficiente detalle para un análisis sólido. Igual te dejo lo que pude inferir:",
    fitLabels: { STRONG: "FIT FUERTE", MODERATE: "FIT MODERADO", WEAK: "FIT DÉBIL", INSUFFICIENT: "INFO INSUFICIENTE" },
    strengths: "FORTALEZAS",
    gaps: "GAPS / RIESGOS",
    copyCv: "Copiar CV",
    copyCover: "Copiar Carta",
    copied: "✓ Copiado",
    historyTitle: "Historial de aplicaciones",
    historyEmpty: "Aún no analizaste ningún job",
    historyCount: (n) => `${n} aplicaciones guardadas`,
    historyEmptyDesc: "El historial aparece acá una vez que analices tu primer job.",
    cvBaseTitle: "CV Base",
    cvBaseDesc: "Este es el CV que se usa como input para todos los análisis. Editalo cuando cambien tus datos.",
    saveCv: "Guardar CV",
    saved: "✓ Guardado",
    atsBadge: "ATS-friendly · Pegá en Google Docs y descargá como PDF",
    progress: {
      reading: "Leyendo el job description",
      analyzing: "Evaluando tu fit",
      writing: "Escribiendo CV ajustado",
      drafting: "Redactando carta",
      finishing: "Finalizando"
    }
  },
  pt: {
    appName: "Job Copilot",
    subtitle: "Pessoal · Agustina Ricaldoni",
    nav: { analyze: "Analisar", history: "Histórico", cvBase: "CV Base" },
    urlLabel: "URL da vaga",
    urlHint: "Opcional, mas recomendado: fica salvo no seu repositório para revisar antes da entrevista",
    urlPlaceholder: "https://linkedin.com/jobs/...",
    jdLabel: "Descrição da vaga",
    jdPlaceholder: "Cole aqui o texto completo da descrição da vaga...",
    chars: "caracteres",
    analyzing: "Analisando...",
    analyze: "Analisar →",
    error: "Erro ao processar. Tente novamente.",
    tabs: { fit: "Análise de Fit", cv: "CV Ajustado", cover: "Carta" },
    insufficientTitle: "Informação insuficiente",
    insufficientDesc: "A descrição da vaga não tem detalhes suficientes para uma análise sólida. Mesmo assim, deixo o que consegui inferir:",
    fitLabels: { STRONG: "FIT FORTE", MODERATE: "FIT MODERADO", WEAK: "FIT FRACO", INSUFFICIENT: "INFO INSUFICIENTE" },
    strengths: "PONTOS FORTES",
    gaps: "GAPS / RISCOS",
    copyCv: "Copiar CV",
    copyCover: "Copiar Carta",
    copied: "✓ Copiado",
    historyTitle: "Histórico de candidaturas",
    historyEmpty: "Ainda não analisou nenhuma vaga",
    historyCount: (n) => `${n} candidaturas salvas`,
    historyEmptyDesc: "O histórico aparece aqui depois da primeira análise.",
    cvBaseTitle: "CV Base",
    cvBaseDesc: "Este é o CV usado como base para todas as análises. Edite quando seus dados mudarem.",
    saveCv: "Salvar CV",
    saved: "✓ Salvo",
    atsBadge: "ATS-friendly · Cole no Google Docs e baixe como PDF",
    progress: {
      reading: "Lendo a descrição da vaga",
      analyzing: "Avaliando seu fit",
      writing: "Escrevendo CV ajustado",
      drafting: "Redigindo carta",
      finishing: "Finalizando"
    }
  }
};

// System prompt is now handled server-side (backend/app/services/claude.py)

const COLORS = {
  bg: "#ffffff",
  bgAlt: "#f8f9fa",
  border: "#dadce0",
  borderLight: "#e8eaed",
  text: "#202124",
  textSecondary: "#5f6368",
  textTertiary: "#80868b",
  blue: "#1a73e8",
  blueDark: "#1557b0",
  blueLight: "#e8f0fe",
  green: "#188038",
  greenLight: "#e6f4ea",
  red: "#d93025",
  redLight: "#fce8e6",
  yellow: "#b06000",
  yellowLight: "#fef7e0",
  orange: "#e8710a",
  orangeLight: "#feefe3",
  cvHeading: "#1967d2",  // Blue for CV section headings
  cvSubHeading: "#1a73e8", // Slightly lighter blue for company/role
};

const FitBadge = ({ score, lang }) => {
  const config = {
    STRONG: { bg: COLORS.greenLight, text: COLORS.green },
    MODERATE: { bg: COLORS.yellowLight, text: COLORS.yellow },
    WEAK: { bg: COLORS.redLight, text: COLORS.red },
    INSUFFICIENT: { bg: COLORS.orangeLight, text: COLORS.orange },
  };
  const c = config[score] || config.MODERATE;
  const label = I18N[lang].fitLabels[score] || score;
  return (
    <span style={{
      background: c.bg, color: c.text,
      padding: "6px 14px", borderRadius: "16px",
      fontSize: "12px", fontWeight: "600", letterSpacing: "0.5px",
      whiteSpace: "nowrap"
    }}>
      {label}
    </span>
  );
};

// Convert CV text with **bold markers** to formatted HTML for clipboard
// Preserves bold + blue headings when pasted into Google Docs / Word
const cvTextToHtml = (text) => {
  const lines = text.split("\n");
  const htmlLines = lines.map(line => {
    const trimmed = line.trim();

    if (trimmed === "") {
      return "<p>&nbsp;</p>";
    }

    // Whole line bold = section heading
    const wholeLineBoldMatch = trimmed.match(/^\*\*(.+)\*\*$/);
    if (wholeLineBoldMatch) {
      const content = wholeLineBoldMatch[1];
      const isMainSection = /^[A-ZÁÉÍÓÚÑ\s&,:\-/()|]+$/.test(content) && content.length > 3;

      if (isMainSection) {
        // Main section heading: blue, bold, larger
        return `<h2 style="color:#1967d2;font-weight:700;font-size:14pt;margin:14pt 0 4pt 0;font-family:Arial,sans-serif;">${escapeHtml(content)}</h2>`;
      } else {
        // Sub heading (company/role): lighter blue, bold
        return `<p style="color:#1a73e8;font-weight:700;font-size:11pt;margin:6pt 0 2pt 0;font-family:Arial,sans-serif;">${escapeHtml(content)}</p>`;
      }
    }

    // Line with inline **bold** parts
    const parts = line.split(/(\*\*[^*]+\*\*)/g);
    const htmlParts = parts.map(part => {
      const inlineBold = part.match(/^\*\*(.+)\*\*$/);
      if (inlineBold) {
        return `<strong>${escapeHtml(inlineBold[1])}</strong>`;
      }
      return escapeHtml(part);
    }).join("");

    return `<p style="margin:2pt 0;font-family:Arial,sans-serif;font-size:10.5pt;line-height:1.5;">${htmlParts}</p>`;
  });

  return `<div style="font-family:Arial,sans-serif;color:#202124;">${htmlLines.join("")}</div>`;
};

const escapeHtml = (str) => {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
};

// Plain text version (strip ** markers) for fallback / plain text targets
const cvTextToPlain = (text) => text.replace(/\*\*/g, "");

const CopyButton = ({ text, label, copiedLabel, formatted = false }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      if (formatted) {
        // Rich copy: HTML for Docs/Word + plain text fallback
        const html = cvTextToHtml(text);
        const plain = cvTextToPlain(text);

        if (navigator.clipboard && window.ClipboardItem) {
          const blob = new Blob([html], { type: "text/html" });
          const plainBlob = new Blob([plain], { type: "text/plain" });
          await navigator.clipboard.write([
            new ClipboardItem({
              "text/html": blob,
              "text/plain": plainBlob
            })
          ]);
        } else {
          // Fallback for older browsers
          await navigator.clipboard.writeText(plain);
        }
      } else {
        // Plain text only (cover letter)
        await navigator.clipboard.writeText(text);
      }

      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      // Last resort fallback
      try {
        await navigator.clipboard.writeText(formatted ? cvTextToPlain(text) : text);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
      } catch (e) {
        console.error("Copy failed:", e);
      }
    }
  };

  return (
    <button onClick={handleCopy} style={{
      background: copied ? COLORS.greenLight : COLORS.bg,
      color: copied ? COLORS.green : COLORS.blue,
      border: `1px solid ${copied ? COLORS.green : COLORS.border}`,
      padding: "8px 16px", borderRadius: "6px",
      fontSize: "13px", cursor: "pointer",
      fontWeight: "500", transition: "all 0.15s",
      fontFamily: "inherit"
    }}>
      {copied ? copiedLabel : label}
    </button>
  );
};

// Renders CV with bold formatting from **markers**
// Lines that are entirely **bold** become blue section headings
// Inline **text** becomes bold dark text
const FormattedCV = ({ text }) => {
  const lines = text.split("\n");

  return (
    <div style={{
      background: COLORS.bg,
      border: `1px solid ${COLORS.borderLight}`,
      borderRadius: "8px",
      padding: "40px 48px",
      fontSize: "13px",
      lineHeight: "1.7",
      color: COLORS.text,
      fontFamily: "'Google Sans', 'Roboto', sans-serif",
      whiteSpace: "pre-wrap"
    }}>
      {lines.map((line, idx) => {
        const trimmed = line.trim();

        // Empty line
        if (trimmed === "") {
          return <div key={idx} style={{ height: "10px" }} />;
        }

        // Whole line is bold (section heading) — pattern: **TEXT** with nothing else
        const wholeLineBoldMatch = trimmed.match(/^\*\*(.+)\*\*$/);
        if (wholeLineBoldMatch) {
          const content = wholeLineBoldMatch[1];
          // Detect if it's a top-level section (all caps, common headings)
          const isMainSection = /^[A-ZÁÉÍÓÚÑ\s&,:\-/()|]+$/.test(content) && content.length > 3;
          const isCompanyOrRole = !isMainSection;

          return (
            <div key={idx} style={{
              fontSize: isMainSection ? "14px" : "13.5px",
              fontWeight: "700",
              color: isMainSection ? COLORS.cvHeading : COLORS.cvSubHeading,
              marginTop: isMainSection ? "16px" : "8px",
              marginBottom: "4px",
              letterSpacing: isMainSection ? "0.5px" : "0",
            }}>
              {content}
            </div>
          );
        }

        // Line contains inline **bold** segments
        const parts = line.split(/(\*\*[^*]+\*\*)/g);
        return (
          <div key={idx} style={{ minHeight: "1.7em" }}>
            {parts.map((part, i) => {
              const inlineBold = part.match(/^\*\*(.+)\*\*$/);
              if (inlineBold) {
                return (
                  <strong key={i} style={{ fontWeight: "700", color: COLORS.text }}>
                    {inlineBold[1]}
                  </strong>
                );
              }
              return <span key={i}>{part}</span>;
            })}
          </div>
        );
      })}
    </div>
  );
};

// Animated progress bar component
const ProgressBar = ({ steps, currentStep }) => {
  return (
    <div style={{
      background: COLORS.bg,
      border: `1px solid ${COLORS.borderLight}`,
      borderRadius: "12px",
      padding: "24px 28px",
      marginBottom: "24px"
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px" }}>
        <div style={{ fontSize: "13px", color: COLORS.text, fontWeight: "500" }}>
          {steps[currentStep]?.label}
        </div>
        <div style={{ fontSize: "12px", color: COLORS.textTertiary }}>
          {currentStep + 1} / {steps.length}
        </div>
      </div>

      {/* Progress bar */}
      <div style={{
        height: "4px",
        background: COLORS.bgAlt,
        borderRadius: "2px",
        overflow: "hidden",
        marginBottom: "16px"
      }}>
        <div style={{
          height: "100%",
          width: `${((currentStep + 1) / steps.length) * 100}%`,
          background: `linear-gradient(90deg, ${COLORS.blue}, #4285f4)`,
          borderRadius: "2px",
          transition: "width 0.5s ease"
        }} />
      </div>

      {/* Step dots */}
      <div style={{ display: "flex", justifyContent: "space-between", gap: "8px" }}>
        {steps.map((step, i) => (
          <div key={i} style={{
            flex: 1,
            display: "flex",
            flexDirection: "column",
            alignItems: "center",
            gap: "6px",
            opacity: i <= currentStep ? 1 : 0.4,
            transition: "opacity 0.3s"
          }}>
            <div style={{
              width: "8px",
              height: "8px",
              borderRadius: "50%",
              background: i < currentStep ? COLORS.green : (i === currentStep ? COLORS.blue : COLORS.border),
              animation: i === currentStep ? "pulse 1.2s ease-in-out infinite" : "none"
            }} />
            <div style={{
              fontSize: "10px",
              color: i === currentStep ? COLORS.text : COLORS.textTertiary,
              textAlign: "center",
              fontWeight: i === currentStep ? "500" : "400",
              lineHeight: "1.3"
            }}>
              {step.short}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

const detectDefaultLang = () => {
  try {
    const tz = Intl.DateTimeFormat().resolvedOptions().timeZone || "";
    if (tz.includes("Sao_Paulo") || tz.includes("Brasilia") || tz.includes("Manaus") ||
        tz.includes("Fortaleza") || tz.includes("Recife") || tz.includes("Belem")) {
      return "pt";
    }
  } catch (e) {}
  return "es";
};

export default function JobCopilot() {
  const [uiLang, setUiLang] = useState(detectDefaultLang());
  const [jobText, setJobText] = useState("");
  const [jobUrl, setJobUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [progressStep, setProgressStep] = useState(0);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [activeTab, setActiveTab] = useState("fit");
  const [view, setView] = useState("analyzer");
  const [history, setHistory] = useState([]);
  const [baseCv, setBaseCv] = useState(DEFAULT_CV);
  const [cvDraft, setCvDraft] = useState(DEFAULT_CV);
  const [cvSaved, setCvSaved] = useState(false);
  const progressIntervalRef = useRef(null);

  const t = I18N[uiLang];

  const progressSteps = [
    { label: t.progress.reading, short: t.progress.reading.split(" ").slice(0, 2).join(" ") },
    { label: t.progress.analyzing, short: t.progress.analyzing.split(" ").slice(0, 2).join(" ") },
    { label: t.progress.writing, short: t.progress.writing.split(" ").slice(0, 2).join(" ") },
    { label: t.progress.drafting, short: t.progress.drafting.split(" ").slice(0, 2).join(" ") },
    { label: t.progress.finishing, short: t.progress.finishing },
  ];

  useEffect(() => {
    const load = async () => {
      // Load active CV from backend
      try {
        const cvs = await listBaseCVs();
        const active = cvs.find(c => c.is_active);
        if (active) {
          setBaseCv(active.content);
          setCvDraft(active.content);
        }
      } catch (e) { /* no user yet — use default CV */ }

      // Load history from backend
      try {
        const apps = await listApplications(50, 0);
        const mapped = apps.map(a => ({
          id: a.id,
          date: a.created_at,
          company: a.company,
          jobTitle: a.job_title,
          fitScore: a.fit_score,
          sufficient: a.sufficient,
          jobUrl: a.job_url || "",
          jobText: "",
          result: null,
        }));
        setHistory(mapped);
      } catch (e) { /* no user yet */ }

      // UI language from localStorage (lightweight, no backend needed)
      try {
        const saved = localStorage.getItem("jc_ui_lang");
        if (saved) setUiLang(saved);
      } catch (e) {}
    };
    load();

    return () => {
      if (progressIntervalRef.current) clearInterval(progressIntervalRef.current);
    };
  }, []);

  const startProgress = () => {
    setProgressStep(0);
    let step = 0;
    // Advance through steps over ~12 seconds (slightly less than expected total)
    // Steps 0-3 advance every ~3s, last step waits for actual completion
    progressIntervalRef.current = setInterval(() => {
      step++;
      if (step >= progressSteps.length - 1) {
        // Stay on last step until API responds
        setProgressStep(progressSteps.length - 1);
        clearInterval(progressIntervalRef.current);
        progressIntervalRef.current = null;
      } else {
        setProgressStep(step);
      }
    }, 3000);
  };

  const stopProgress = () => {
    if (progressIntervalRef.current) {
      clearInterval(progressIntervalRef.current);
      progressIntervalRef.current = null;
    }
  };

  const changeLang = (lang) => {
    setUiLang(lang);
    try { localStorage.setItem("jc_ui_lang", lang); } catch (e) {}
  };

  const saveCv = async () => {
    try {
      await createBaseCV(cvDraft);
      setBaseCv(cvDraft);
      setCvSaved(true);
      setTimeout(() => setCvSaved(false), 2000);
    } catch (e) {
      setError(t.error);
    }
  };

  const saveToHistory = (entry) => {
    // Backend already persisted the application; just update local state
    const newHistory = [entry, ...history].slice(0, 50);
    setHistory(newHistory);
  };

  const deleteFromHistory = (id) => {
    // Remove from local display only (backend retains the record)
    const newHistory = history.filter(h => h.id !== id);
    setHistory(newHistory);
  };

  const loadFromHistory = async (entry) => {
    // Fetch full detail from backend
    try {
      const detail = await getApplication(entry.id);
      const rebuilt = {
        sufficient: detail.sufficient,
        language: detail.language,
        company: detail.company,
        jobTitle: detail.job_title,
        fit: {
          score: detail.fit_score,
          summary: detail.fit_summary || "",
          strengths: detail.fit_strengths || [],
          gaps: detail.fit_gaps || [],
        },
        cv: detail.tailored_cv || "",
        coverLetter: detail.cover_letter || "",
      };
      setResult(rebuilt);
      setJobText(detail.job_description);
      setJobUrl(detail.job_url || "");
      setView("analyzer");
      setActiveTab("fit");
    } catch (e) {
      setError(t.error);
    }
  };

  const handleAnalyze = async () => {
    if (!jobText.trim()) return;
    setLoading(true);
    setError(null);
    setResult(null);
    startProgress();

    try {
      const parsed = await analyzeJob(jobText, jobUrl || undefined);

      stopProgress();
      setProgressStep(progressSteps.length - 1);

      // Brief delay so user sees "finishing" complete
      setTimeout(() => {
        setResult(parsed);
        setActiveTab("fit");
      }, 300);

      const entry = {
        id: Date.now().toString(),
        date: new Date().toISOString(),
        company: parsed.company || "\u2014",
        jobTitle: parsed.jobTitle || "\u2014",
        fitScore: parsed.fit.score,
        sufficient: parsed.sufficient,
        jobUrl: jobUrl,
        jobText: jobText,
        result: parsed,
      };
      saveToHistory(entry);
    } catch (err) {
      stopProgress();
      setError(t.error);
    } finally {
      setLoading(false);
    }
  };

  const tabs = [
    { id: "fit", label: t.tabs.fit },
    { id: "cv", label: t.tabs.cv },
    { id: "cover", label: t.tabs.cover },
  ];

  const formatDate = (iso) => {
    const d = new Date(iso);
    const locale = uiLang === "pt" ? "pt-BR" : "es-AR";
    return d.toLocaleDateString(locale, { day: "2-digit", month: "short", year: "numeric" }) +
           " · " + d.toLocaleTimeString(locale, { hour: "2-digit", minute: "2-digit" });
  };

  return (
    <div style={{
      minHeight: "100vh",
      background: COLORS.bgAlt,
      fontFamily: "'Google Sans', 'Roboto', -apple-system, sans-serif",
      color: COLORS.text,
    }}>
      <style>{`
        @import url('https://fonts.googleapis.com/css2?family=Google+Sans:wght@400;500;700&family=Roboto+Mono:wght@400;500&display=swap');
        * { box-sizing: border-box; }
        body { margin: 0; }
        ::-webkit-scrollbar { width: 8px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #dadce0; border-radius: 4px; }
        textarea:focus, input:focus { outline: none; border-color: ${COLORS.blue}; box-shadow: 0 0 0 1px ${COLORS.blue}; }
        .nav-btn { transition: all 0.15s; }
        .nav-btn:hover { background: ${COLORS.bgAlt}; }
        .primary-btn { transition: all 0.15s; }
        .primary-btn:hover:not(:disabled) { background: ${COLORS.blueDark} !important; box-shadow: 0 1px 3px rgba(0,0,0,0.12); }
        .history-item { transition: all 0.15s; }
        .history-item:hover { background: ${COLORS.bgAlt}; border-color: ${COLORS.blue}; }
        @keyframes pulse {
          0%, 100% { transform: scale(1); opacity: 1; }
          50% { transform: scale(1.4); opacity: 0.7; }
        }
        @keyframes fadeIn {
          from { opacity: 0; transform: translateY(8px); }
          to { opacity: 1; transform: translateY(0); }
        }
      `}</style>

      <div style={{
        background: COLORS.bg,
        borderBottom: `1px solid ${COLORS.borderLight}`,
        padding: "16px 32px",
        display: "flex", alignItems: "center", justifyContent: "space-between",
        position: "sticky", top: 0, zIndex: 10,
      }}>
        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <div style={{
            width: "32px", height: "32px", borderRadius: "8px",
            background: `linear-gradient(135deg, ${COLORS.blue}, #4285f4)`,
            display: "flex", alignItems: "center", justifyContent: "center",
            color: "white", fontWeight: "700", fontSize: "16px"
          }}>
            J
          </div>
          <div>
            <div style={{ fontSize: "18px", fontWeight: "500", color: COLORS.text }}>
              {t.appName}
            </div>
            <div style={{ fontSize: "11px", color: COLORS.textTertiary }}>
              {t.subtitle}
            </div>
          </div>
        </div>

        <div style={{ display: "flex", alignItems: "center", gap: "12px" }}>
          <div style={{ display: "flex", gap: "4px" }}>
            {[
              { id: "analyzer", label: t.nav.analyze },
              { id: "history", label: `${t.nav.history} (${history.length})` },
              { id: "cv-editor", label: t.nav.cvBase },
            ].map(item => (
              <button
                key={item.id}
                className="nav-btn"
                onClick={() => setView(item.id)}
                style={{
                  background: view === item.id ? COLORS.blueLight : "transparent",
                  color: view === item.id ? COLORS.blueDark : COLORS.textSecondary,
                  border: "none", padding: "8px 16px",
                  fontSize: "13px", fontWeight: "500",
                  cursor: "pointer", borderRadius: "6px",
                  fontFamily: "inherit"
                }}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div style={{
            display: "flex", gap: "2px",
            background: COLORS.bgAlt,
            border: `1px solid ${COLORS.borderLight}`,
            borderRadius: "6px", padding: "2px"
          }}>
            {[{ code: "es", label: "ES" }, { code: "pt", label: "PT" }].map(l => (
              <button
                key={l.code}
                onClick={() => changeLang(l.code)}
                style={{
                  background: uiLang === l.code ? COLORS.bg : "transparent",
                  color: uiLang === l.code ? COLORS.blueDark : COLORS.textSecondary,
                  border: "none", padding: "4px 10px",
                  fontSize: "11px", fontWeight: "600",
                  cursor: "pointer", borderRadius: "4px",
                  fontFamily: "inherit",
                  boxShadow: uiLang === l.code ? "0 1px 2px rgba(0,0,0,0.08)" : "none"
                }}
              >
                {l.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      <div style={{ maxWidth: "960px", margin: "0 auto", padding: "32px" }}>

        {view === "analyzer" && (
          <>
            <div style={{
              background: COLORS.bg,
              border: `1px solid ${COLORS.borderLight}`,
              borderRadius: "12px",
              padding: "28px",
              marginBottom: "24px"
            }}>
              <div style={{ marginBottom: "20px" }}>
                <label style={{ fontSize: "12px", color: COLORS.textSecondary, fontWeight: "500", display: "block", marginBottom: "8px" }}>
                  {t.urlLabel}
                </label>
                <input
                  value={jobUrl}
                  onChange={e => setJobUrl(e.target.value)}
                  placeholder={t.urlPlaceholder}
                  style={{
                    width: "100%", background: COLORS.bg,
                    border: `1px solid ${COLORS.border}`,
                    color: COLORS.text, padding: "10px 14px",
                    borderRadius: "8px", fontSize: "14px",
                    fontFamily: "inherit"
                  }}
                />
                <div style={{ fontSize: "11px", color: COLORS.textTertiary, marginTop: "6px", lineHeight: "1.4" }}>
                  {t.urlHint}
                </div>
              </div>

              <div>
                <label style={{ fontSize: "12px", color: COLORS.textSecondary, fontWeight: "500", display: "block", marginBottom: "8px" }}>
                  {t.jdLabel}
                </label>
                <textarea
                  value={jobText}
                  onChange={e => setJobText(e.target.value)}
                  placeholder={t.jdPlaceholder}
                  rows={10}
                  style={{
                    width: "100%", background: COLORS.bg,
                    border: `1px solid ${COLORS.border}`,
                    color: COLORS.text, padding: "14px",
                    borderRadius: "8px", fontSize: "13px",
                    lineHeight: "1.6", resize: "vertical",
                    fontFamily: "inherit"
                  }}
                />
              </div>

              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "16px" }}>
                <div style={{ fontSize: "12px", color: COLORS.textTertiary }}>
                  {jobText.length > 0 && `${jobText.length} ${t.chars}`}
                </div>
                <button
                  className="primary-btn"
                  onClick={handleAnalyze}
                  disabled={loading || !jobText.trim()}
                  style={{
                    background: loading || !jobText.trim() ? COLORS.borderLight : COLORS.blue,
                    color: loading || !jobText.trim() ? COLORS.textTertiary : "white",
                    border: "none", padding: "10px 24px",
                    fontWeight: "500", fontSize: "14px",
                    cursor: loading || !jobText.trim() ? "not-allowed" : "pointer",
                    borderRadius: "6px", fontFamily: "inherit"
                  }}
                >
                  {loading ? t.analyzing : t.analyze}
                </button>
              </div>
            </div>

            {loading && (
              <ProgressBar steps={progressSteps} currentStep={progressStep} />
            )}

            {error && (
              <div style={{
                background: COLORS.redLight, color: COLORS.red,
                padding: "12px 16px", borderRadius: "8px",
                fontSize: "13px", marginBottom: "24px",
                border: `1px solid ${COLORS.red}33`
              }}>
                {error}
              </div>
            )}

            {result && (
              <div style={{ animation: "fadeIn 0.3s ease" }}>
                {result.sufficient === false && (
                  <div style={{
                    background: COLORS.orangeLight,
                    border: `1px solid ${COLORS.orange}55`,
                    borderRadius: "8px",
                    padding: "16px 20px",
                    marginBottom: "16px",
                    display: "flex",
                    gap: "12px",
                    alignItems: "flex-start"
                  }}>
                    <div style={{
                      fontSize: "18px",
                      lineHeight: "1",
                      marginTop: "2px"
                    }}>⚠</div>
                    <div>
                      <div style={{ fontSize: "13px", fontWeight: "600", color: COLORS.orange, marginBottom: "4px" }}>
                        {t.insufficientTitle}
                      </div>
                      <div style={{ fontSize: "13px", color: COLORS.text, lineHeight: "1.5" }}>
                        {t.insufficientDesc}
                      </div>
                    </div>
                  </div>
                )}

                <div style={{
                  background: COLORS.bg,
                  border: `1px solid ${COLORS.borderLight}`,
                  borderRadius: "12px 12px 0 0",
                  padding: "20px 24px",
                  borderBottom: "none",
                  display: "flex", justifyContent: "space-between", alignItems: "center",
                  flexWrap: "wrap", gap: "12px"
                }}>
                  <div>
                    <div style={{ fontSize: "18px", fontWeight: "500", color: COLORS.text, marginBottom: "4px" }}>
                      {result.company}
                    </div>
                    <div style={{ fontSize: "13px", color: COLORS.textSecondary }}>
                      {result.jobTitle}
                    </div>
                  </div>
                  <FitBadge score={result.fit.score} lang={uiLang} />
                </div>

                <div style={{
                  background: COLORS.bg,
                  borderLeft: `1px solid ${COLORS.borderLight}`,
                  borderRight: `1px solid ${COLORS.borderLight}`,
                  borderBottom: `1px solid ${COLORS.borderLight}`,
                  display: "flex", padding: "0 12px"
                }}>
                  {tabs.map(tab => (
                    <button
                      key={tab.id}
                      onClick={() => setActiveTab(tab.id)}
                      style={{
                        background: "none", border: "none",
                        borderBottom: activeTab === tab.id ? `3px solid ${COLORS.blue}` : "3px solid transparent",
                        color: activeTab === tab.id ? COLORS.blue : COLORS.textSecondary,
                        padding: "14px 20px", cursor: "pointer",
                        fontSize: "13px", fontWeight: "500",
                        fontFamily: "inherit", transition: "all 0.15s"
                      }}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>

                <div style={{
                  background: COLORS.bg,
                  border: `1px solid ${COLORS.borderLight}`,
                  borderTop: "none",
                  borderRadius: "0 0 12px 12px",
                  padding: "28px"
                }}>
                  {activeTab === "fit" && (
                    <div>
                      <p style={{
                        fontSize: "14px", lineHeight: "1.7",
                        color: COLORS.text, marginBottom: "24px",
                        marginTop: 0,
                        background: COLORS.bgAlt,
                        padding: "16px 20px", borderRadius: "8px",
                        borderLeft: `3px solid ${COLORS.blue}`
                      }}>
                        {result.fit.summary}
                      </p>

                      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px" }}>
                        <div style={{
                          background: COLORS.greenLight,
                          border: `1px solid ${COLORS.green}33`,
                          borderRadius: "8px", padding: "20px"
                        }}>
                          <div style={{ fontSize: "12px", color: COLORS.green, fontWeight: "600", marginBottom: "12px", letterSpacing: "0.5px" }}>
                            ✓ {t.strengths}
                          </div>
                          {result.fit.strengths.map((s, i) => (
                            <div key={i} style={{ fontSize: "13px", color: COLORS.text, marginBottom: "10px", lineHeight: "1.5" }}>
                              • {s}
                            </div>
                          ))}
                        </div>

                        <div style={{
                          background: COLORS.redLight,
                          border: `1px solid ${COLORS.red}33`,
                          borderRadius: "8px", padding: "20px"
                        }}>
                          <div style={{ fontSize: "12px", color: COLORS.red, fontWeight: "600", marginBottom: "12px", letterSpacing: "0.5px" }}>
                            ✗ {t.gaps}
                          </div>
                          {result.fit.gaps.map((g, i) => (
                            <div key={i} style={{ fontSize: "13px", color: COLORS.text, marginBottom: "10px", lineHeight: "1.5" }}>
                              • {g}
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}

                  {activeTab === "cv" && (
                    <div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", flexWrap: "wrap", gap: "8px" }}>
                        <div style={{
                          fontSize: "11px", color: COLORS.green,
                          background: COLORS.greenLight,
                          padding: "4px 10px", borderRadius: "4px",
                          fontWeight: "500"
                        }}>
                          {t.atsBadge}
                        </div>
                        <CopyButton text={result.cv} label={t.copyCv} copiedLabel={t.copied} formatted={true} />
                      </div>
                      <FormattedCV text={result.cv} />
                    </div>
                  )}

                  {activeTab === "cover" && (
                    <div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "16px", flexWrap: "wrap", gap: "8px" }}>
                        <div style={{
                          fontSize: "11px", color: COLORS.green,
                          background: COLORS.greenLight,
                          padding: "4px 10px", borderRadius: "4px",
                          fontWeight: "500"
                        }}>
                          {t.atsBadge}
                        </div>
                        <CopyButton text={result.coverLetter} label={t.copyCover} copiedLabel={t.copied} />
                      </div>
                      <div style={{
                        background: COLORS.bg,
                        border: `1px solid ${COLORS.borderLight}`,
                        borderRadius: "8px", padding: "40px 48px",
                        fontSize: "14px", lineHeight: "1.8",
                        color: COLORS.text, whiteSpace: "pre-wrap",
                        fontFamily: "'Google Sans', sans-serif"
                      }}>
                        {result.coverLetter}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </>
        )}

        {view === "history" && (
          <div>
            <div style={{ marginBottom: "20px" }}>
              <h2 style={{ fontSize: "20px", fontWeight: "500", margin: 0, marginBottom: "4px" }}>
                {t.historyTitle}
              </h2>
              <p style={{ fontSize: "13px", color: COLORS.textSecondary, margin: 0 }}>
                {history.length === 0 ? t.historyEmpty : t.historyCount(history.length)}
              </p>
            </div>

            {history.length === 0 ? (
              <div style={{
                background: COLORS.bg,
                border: `1px dashed ${COLORS.border}`,
                borderRadius: "12px", padding: "60px 20px",
                textAlign: "center", color: COLORS.textTertiary
              }}>
                <div style={{ fontSize: "14px" }}>{t.historyEmptyDesc}</div>
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "8px" }}>
                {history.map(entry => (
                  <div
                    key={entry.id}
                    className="history-item"
                    style={{
                      background: COLORS.bg,
                      border: `1px solid ${COLORS.borderLight}`,
                      borderRadius: "8px",
                      padding: "16px 20px",
                      cursor: "pointer",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "center",
                      gap: "12px"
                    }}
                    onClick={() => loadFromHistory(entry)}
                  >
                    <div style={{ flex: 1, minWidth: 0 }}>
                      <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "6px", flexWrap: "wrap" }}>
                        <div style={{ fontSize: "15px", fontWeight: "500", color: COLORS.text }}>
                          {entry.company}
                        </div>
                        <FitBadge score={entry.fitScore} lang={uiLang} />
                      </div>
                      <div style={{ fontSize: "13px", color: COLORS.textSecondary, marginBottom: "4px" }}>
                        {entry.jobTitle}
                      </div>
                      <div style={{ fontSize: "11px", color: COLORS.textTertiary }}>
                        {formatDate(entry.date)}
                        {entry.jobUrl && " · " + entry.jobUrl.slice(0, 40) + "..."}
                      </div>
                    </div>
                    <button
                      onClick={(e) => { e.stopPropagation(); deleteFromHistory(entry.id); }}
                      style={{
                        background: "none", border: "none",
                        color: COLORS.textTertiary, cursor: "pointer",
                        fontSize: "20px", padding: "4px 10px",
                        borderRadius: "4px", lineHeight: "1"
                      }}
                      title="Eliminar"
                    >
                      ×
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {view === "cv-editor" && (
          <div>
            <div style={{ marginBottom: "20px", display: "flex", justifyContent: "space-between", alignItems: "flex-end", flexWrap: "wrap", gap: "12px" }}>
              <div>
                <h2 style={{ fontSize: "20px", fontWeight: "500", margin: 0, marginBottom: "4px" }}>
                  {t.cvBaseTitle}
                </h2>
                <p style={{ fontSize: "13px", color: COLORS.textSecondary, margin: 0 }}>
                  {t.cvBaseDesc}
                </p>
              </div>
              <button
                className="primary-btn"
                onClick={saveCv}
                disabled={cvDraft === baseCv}
                style={{
                  background: cvSaved ? COLORS.green : (cvDraft === baseCv ? COLORS.borderLight : COLORS.blue),
                  color: cvDraft === baseCv && !cvSaved ? COLORS.textTertiary : "white",
                  border: "none", padding: "10px 24px",
                  fontWeight: "500", fontSize: "14px",
                  cursor: cvDraft === baseCv ? "not-allowed" : "pointer",
                  borderRadius: "6px", fontFamily: "inherit"
                }}
              >
                {cvSaved ? t.saved : t.saveCv}
              </button>
            </div>

            <textarea
              value={cvDraft}
              onChange={e => setCvDraft(e.target.value)}
              rows={30}
              style={{
                width: "100%", background: COLORS.bg,
                border: `1px solid ${COLORS.border}`,
                color: COLORS.text, padding: "20px",
                borderRadius: "8px", fontSize: "12.5px",
                lineHeight: "1.7", resize: "vertical",
                fontFamily: "'Roboto Mono', monospace"
              }}
            />
          </div>
        )}
      </div>
    </div>
  );
}
