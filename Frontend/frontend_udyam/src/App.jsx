import { useEffect, useState } from "react";

const API_BASE = "http://127.0.0.1:8000";

export default function App() {
  const [schema, setSchema] = useState(null);
  const [stepIndex, setStepIndex] = useState(0);
  const [formData, setFormData] = useState({});
  const [errors, setErrors] = useState({});

  const backendKeyMap = {
    aadhaar: "txtAadhaar",
    name: "txtNameAsPerAadhaar",
    otp: "txtOTP",
    pan: "txtPAN",
  };

  useEffect(() => {
    fetch("/form_schema.json")
      .then((r) => r.json())
      .then((data) => {
        setSchema(data);
        const init = {};
        data?.steps?.forEach((s) =>
          s.fields?.forEach((f) => {
            if (f.default !== undefined) init[f.id] = f.default;
          })
        );
        setFormData(init);
      })
      .catch((e) => console.error("Failed to load schema:", e));
  }, []);

  const steps = schema?.steps ?? [];
  const currentStep = steps[stepIndex];

  const setVal = (id, value) => setFormData((p) => ({ ...p, [id]: value }));

  const validateStep = () => {
    const newErr = {};
    currentStep?.fields?.forEach((f) => {
      const val = formData[f.id] ?? "";
      if (f.id === backendKeyMap.pan) return;
      if (f.required && !val) {
        newErr[f.id] = "This field is required";
        return;
      }
      if (f.pattern && val) {
        try {
          const re = new RegExp(f.pattern);
          if (!re.test(String(val))) newErr[f.id] = "Invalid format";
        } catch {}
      }
      if (f.maxlength && String(val).length > Number(f.maxlength)) {
        newErr[f.id] = `Max length is ${f.maxlength}`;
      }
    });
    setErrors(newErr);
    return Object.keys(newErr).length === 0;
  };

  const goNext = async () => {
    if (!validateStep()) return;
    if (stepIndex < steps.length - 1) {
      setStepIndex((i) => i + 1);
    } else {
      await submitToBackend();
    }
  };

  const goPrev = () => setStepIndex((i) => Math.max(0, i - 1));

  const submitToBackend = async () => {
    const payload = {
      aadhaar: formData[backendKeyMap.aadhaar] ?? "",
      name: formData[backendKeyMap.name] ?? "",
      otp: formData[backendKeyMap.otp] ?? null,
      pan: formData[backendKeyMap.pan] ?? "",
    };

    try {
      const res = await fetch(`${API_BASE}/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await res.json();
      if (!res.ok) {
        const msg =
          data?.detail ||
          (Array.isArray(data) && data[0]?.msg) ||
          "Submission failed";
        alert(`❌ ${msg}`);
        return;
      }
      alert(`✅ Saved! Submission ID: ${data.id}`);
    } catch {
      alert("Server unreachable. Is the backend running?");
    }
  };

  if (!schema) return <div className="p-6">Loading form…</div>;
  if (!currentStep) return <div className="p-6">Invalid schema</div>;

  return (
    <div className="max-w-2xl mx-auto p-6 space-y-6">
      {/* Progress bar */}
      <div className="flex items-center gap-2">
        {steps.map((s, idx) => (
          <div key={s.step} className="flex-1">
            <div
              className={`h-2 rounded-full ${
                idx <= stepIndex ? "bg-blue-600" : "bg-gray-300"
              }`}
            />
            <div className="text-xs mt-1 text-center truncate">{s.title}</div>
          </div>
        ))}
      </div>

      <h1 className="text-2xl font-bold">{currentStep.title}</h1>

      <form onSubmit={(e) => e.preventDefault()} className="space-y-6">
        {(currentStep.fields || []).map((f) => (
          <div key={f.id} className="space-y-2">
            {f.label && (
              <label htmlFor={f.id} className="block font-medium">
                {f.label}
                {f.required && f.id !== backendKeyMap.pan ? " *" : ""}
              </label>
            )}

            {f.type === "select" ? (
              <select
                id={f.id}
                name={f.name || f.id}
                value={formData[f.id] ?? ""}
                onChange={(e) => setVal(f.id, e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="">-- Select --</option>
                {(f.options || []).map((opt) => (
                  <option key={opt.value ?? opt} value={opt.value ?? opt}>
                    {opt.label ?? opt}
                  </option>
                ))}
              </select>
            ) : (
              <input
                id={f.id}
                name={f.name || f.id}
                type={f.type || "text"}
                placeholder={f.placeholder}
                maxLength={f.maxlength ? parseInt(f.maxlength) : undefined}
                value={formData[f.id] ?? ""}
                onChange={(e) => setVal(f.id, e.target.value)}
                className="w-full border border-gray-300 rounded-lg px-4 py-2 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
            )}

            {errors[f.id] && (
              <p className="text-red-600 text-sm">{errors[f.id]}</p>
            )}
          </div>
        ))}

        <div className="flex justify-between pt-2">
          <button
            type="button"
            onClick={goPrev}
            disabled={stepIndex === 0}
            className={`bg-gray-200 ${
              stepIndex === 0
                ? "opacity-50 cursor-not-allowed"
                : "hover:bg-gray-300"
            } px-4 py-2 rounded-lg`}
          >
            Back
          </button>

          <button
            type="button"
            onClick={goNext}
            className="bg-blue-600 text-white hover:bg-blue-700 px-4 py-2 rounded-lg"
          >
            {stepIndex < steps.length - 1 ? "Next" : "Submit"}
          </button>
        </div>
      </form>
    </div>
  );
}
