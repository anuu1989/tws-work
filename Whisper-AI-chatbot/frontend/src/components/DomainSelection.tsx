import React from "react";
import { Building2, Users } from "lucide-react";
import { DOMAIN_SELECTION } from "@/constants/constants";

interface DomainSelectionProps {
  onSelectDomain: (_domain: "bank" | "public") => void;
}

const DomainSelection: React.FC<DomainSelectionProps> = ({
  onSelectDomain,
}) => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 via-white to-purple-50 flex items-center justify-center p-6">
      <div className="max-w-4xl w-full">
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-900 mb-3">
            {DOMAIN_SELECTION.TITLE}
          </h1>
          <p className="text-xl text-gray-600">{DOMAIN_SELECTION.SUBTITLE}</p>
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          <button
            onClick={() => onSelectDomain("bank")}
            className="group relative bg-white rounded-2xl shadow-lg hover:shadow-2xl transition-all duration-300 p-8 text-left border-2 border-transparent hover:border-blue-500 hover:-translate-y-1"
          >
            <div className="flex flex-col items-center space-y-6">
              <div className="w-20 h-20 bg-blue-100 rounded-2xl flex items-center justify-center group-hover:bg-blue-500 transition-colors duration-300">
                <Building2 className="w-10 h-10 text-blue-600 group-hover:text-white transition-colors duration-300" />
              </div>

              <div className="text-center">
                <h2 className="text-2xl font-bold text-gray-900 mb-2">
                  {DOMAIN_SELECTION.BANKING.TITLE}
                </h2>
                <p className="text-gray-600 text-sm leading-relaxed">
                  {DOMAIN_SELECTION.BANKING.DESCRIPTION}
                </p>
              </div>

              <div className="w-full pt-4 border-t border-gray-200">
                <ul className="space-y-2 text-sm text-gray-600">
                  {DOMAIN_SELECTION.BANKING.FEATURES.map((feature, index) => (
                    <li key={index} className="flex items-center">
                      <span className="w-1.5 h-1.5 bg-blue-500 rounded-full mr-2"></span>
                      {feature}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="w-full pt-4">
                <div className="bg-blue-500 text-white py-3 px-6 rounded-xl font-semibold text-center group-hover:bg-blue-600 transition-colors duration-300">
                  {DOMAIN_SELECTION.BANKING.BUTTON}
                </div>
              </div>
            </div>
          </button>

          <button
            onClick={() => onSelectDomain("public")}
            className="group relative bg-white rounded-2xl shadow-lg hover:shadow-2xl transition-all duration-300 p-8 text-left border-2 border-transparent hover:border-purple-500 hover:-translate-y-1"
          >
            <div className="flex flex-col items-center space-y-6">
              <div className="w-20 h-20 bg-purple-100 rounded-2xl flex items-center justify-center group-hover:bg-purple-500 transition-colors duration-300">
                <Users className="w-10 h-10 text-purple-600 group-hover:text-white transition-colors duration-300" />
              </div>

              <div className="text-center">
                <h2 className="text-2xl font-bold text-gray-900 mb-2">
                  {DOMAIN_SELECTION.PUBLIC.TITLE}
                </h2>
                <p className="text-gray-600 text-sm leading-relaxed">
                  {DOMAIN_SELECTION.PUBLIC.DESCRIPTION}
                </p>
              </div>

              <div className="w-full pt-4 border-t border-gray-200">
                <ul className="space-y-2 text-sm text-gray-600">
                  {DOMAIN_SELECTION.PUBLIC.FEATURES.map((feature, index) => (
                    <li key={index} className="flex items-center">
                      <span className="w-1.5 h-1.5 bg-purple-500 rounded-full mr-2"></span>
                      {feature}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="w-full pt-4">
                <div className="bg-purple-500 text-white py-3 px-6 rounded-xl font-semibold text-center group-hover:bg-purple-600 transition-colors duration-300">
                  {DOMAIN_SELECTION.PUBLIC.BUTTON}
                </div>
              </div>
            </div>
          </button>
        </div>
      </div>
    </div>
  );
};

export default DomainSelection;
