import type React from 'react';

const MedicalDisclaimer: React.FC = () => {
  return (
    <div className="bg-red-50 border-2 border-red-300 rounded-lg p-8 my-8">
      <div className="flex items-start gap-4">
        <div className="text-4xl flex-shrink-0">⚠️</div>
        <div className="flex-1">
          <h2 className="text-2xl font-bold text-red-900 mb-4">
            Important Medical Disclaimer
          </h2>

          <div className="text-red-800 space-y-4">
            <p>
              <strong>This is a demonstration interface.</strong> Any predictions
              shown are for educational and research purposes only and should
              NOT be used for actual medical decisions.
            </p>

            <div className="bg-red-100 border border-red-400 rounded p-4">
              <p className="font-semibold mb-2">🔴 Critical Notice:</p>
              <ul className="list-disc list-inside space-y-1 text-sm">
                <li>
                  Always consult qualified healthcare professionals before making
                  any clinical decisions
                </li>
                <li>
                  This system is intended to support clinical decision-making, not
                  replace professional medical judgment
                </li>
                <li>
                  Model predictions may contain errors and should be validated by
                  clinical experts
                </li>
                <li>
                  Patient safety and privacy are paramount - follow all applicable
                  regulations (HIPAA, GDPR, etc.)
                </li>
              </ul>
            </div>

            <div>
              <p className="font-semibold mb-2">Data Privacy & Security:</p>
              <p className="text-sm">
                Any patient data entered in this system is for demonstration
                purposes only. In production environments, implement strict
                encryption, access controls, and audit logs to protect sensitive
                health information.
              </p>
            </div>

            <div>
              <p className="font-semibold mb-2">Model Limitations:</p>
              <p className="text-sm">
                The CardiRisk Assist models and all ML systems have limitations.
                They may not account for rare genetic factors, emerging risk markers,
                or individual patient circumstances. Clinical judgment is essential.
              </p>
            </div>

            <p className="text-sm font-semibold pt-2">
              © 2026 CardiRisk Assist. For research and clinical decision support use only.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MedicalDisclaimer;
