import type React from 'react';

const ResourcesSection: React.FC = () => {
  const resources = [
    {
      title: 'Research Paper',
      description: 'Clinical model research and evaluation documentation',
      icon: '📄',
      link: 'https://github.com',
      tags: ['Academic', 'Clinical'],
    },
    {
      title: 'API Documentation',
      description: 'Complete API reference for backend integration',
      icon: '📚',
      link: 'https://github.com',
      tags: ['API', 'Docs'],
    },
    {
      title: 'GitHub Repository',
      description: 'Open source code and model implementations',
      icon: '🔗',
      link: 'https://github.com',
      tags: ['Code', 'Open Source'],
    },
    {
      title: 'Clinical Guidelines',
      description: 'ACC/AHA guidelines for cardiovascular risk assessment',
      icon: '💊',
      link: 'https://github.com',
      tags: ['Clinical', 'Guidelines'],
    },
    {
      title: 'Model Training Data',
      description: 'Information about training datasets and preprocessing',
      icon: '📊',
      link: 'https://github.com',
      tags: ['Data', 'Training'],
    },
    {
      title: 'Quick Start Guide',
      description: 'Step-by-step guide to get started with the platform',
      icon: '🚀',
      link: 'https://github.com',
      tags: ['Tutorial', 'Getting Started'],
    },
  ];

  return (
    <div className="bg-white rounded-lg shadow-lg p-8">
      <h2 className="section-title">Resources & References</h2>
      <p className="text-gray-600 mb-8">
        Access research papers, documentation, and technical resources for the
        CardiRisk Assist clinical prediction platform.
      </p>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {resources.map((resource, idx) => (
          <a
            key={idx}
            href={resource.link}
            target="_blank"
            rel="noopener noreferrer"
            className="card-medical group cursor-pointer transform transition-transform hover:scale-105"
          >
            <div className="text-4xl mb-3 group-hover:scale-110 transition-transform">
              {resource.icon}
            </div>
            <h3 className="text-lg font-semibold text-medical-navy mb-2">
              {resource.title}
            </h3>
            <p className="text-sm text-gray-600 mb-4">{resource.description}</p>
            <div className="flex flex-wrap gap-2">
              {resource.tags.map((tag, tagIdx) => (
                <span
                  key={tagIdx}
                  className="inline-block px-2 py-1 bg-medical-mint text-medical-navy text-xs rounded font-medium"
                >
                  {tag}
                </span>
              ))}
            </div>
            <div className="mt-4 text-medical-clinical font-medium text-sm">
              Learn More →
            </div>
          </a>
        ))}
      </div>

      {/* Key Statistics */}
      <div className="mt-12 bg-gradient-medical text-white rounded-lg p-8">
        <h3 className="text-2xl font-bold mb-6">Platform Statistics</h3>
        <div className="grid grid-cols-1 md:grid-cols-4 gap-8">
          <div className="text-center">
            <p className="text-4xl font-bold mb-2">10K+</p>
            <p className="text-sm opacity-90">Patient Records Analyzed</p>
          </div>
          <div className="text-center">
            <p className="text-4xl font-bold mb-2">90.04%</p>
            <p className="text-sm opacity-90">Model Accuracy</p>
          </div>
          <div className="text-center">
            <p className="text-4xl font-bold mb-2">50+</p>
            <p className="text-sm opacity-90">Healthcare Institutions</p>
          </div>
          <div className="text-center">
            <p className="text-4xl font-bold mb-2">24/7</p>
            <p className="text-sm opacity-90">System Availability</p>
          </div>
        </div>
      </div>

      {/* Contact & Support */}
      <div className="mt-8 grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-6">
          <h4 className="font-semibold text-blue-900 mb-4">📧 Support</h4>
          <p className="text-sm text-blue-800 mb-4">
            For technical support or questions about the platform:
          </p>
          <a
            href="mailto:support@cardiorisk-assist.com"
            className="text-blue-600 hover:text-blue-800 font-medium text-sm"
          >
            support@cardiorisk-assist.com
          </a>
        </div>

        <div className="bg-green-50 border border-green-200 rounded-lg p-6">
          <h4 className="font-semibold text-green-900 mb-4">🤝 Collaboration</h4>
          <p className="text-sm text-green-800 mb-4">
            Interested in research collaboration or integration:
          </p>
          <a
            href="mailto:research@cardiorisk-assist.com"
            className="text-green-600 hover:text-green-800 font-medium text-sm"
          >
            research@cardiorisk-assist.com
          </a>
        </div>
      </div>
    </div>
  );
};

export default ResourcesSection;
