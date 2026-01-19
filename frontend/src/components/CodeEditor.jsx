import React, { useState, useCallback } from 'react';
import PropTypes from 'prop-types';

/**
 * Code editor component for submitting code for review.
 */
export function CodeEditor({ onSubmit, initialCode = '', languages = [] }) {
  const [code, setCode] = useState(initialCode);
  const [language, setLanguage] = useState(languages[0] || 'python');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleCodeChange = useCallback((event) => {
    setCode(event.target.value);
    setError(null);
  }, []);

  const handleLanguageChange = useCallback((event) => {
    setLanguage(event.target.value);
  }, []);

  const handleSubmit = useCallback(async (event) => {
    event.preventDefault();

    if (!code.trim()) {
      setError('Please enter some code to review');
      return;
    }

    setIsSubmitting(true);
    setError(null);

    try {
      await onSubmit({ code, language });
    } catch (err) {
      setError(err.message || 'Failed to submit code for review');
    } finally {
      setIsSubmitting(false);
    }
  }, [code, language, onSubmit]);

  const handleClear = useCallback(() => {
    setCode('');
    setError(null);
  }, []);

  return (
    <form onSubmit={handleSubmit} className="code-editor">
      <div className="editor-header">
        <label htmlFor="language-select">Language:</label>
        <select
          id="language-select"
          value={language}
          onChange={handleLanguageChange}
          disabled={isSubmitting}
        >
          {languages.map((lang) => (
            <option key={lang} value={lang}>
              {lang}
            </option>
          ))}
        </select>
      </div>

      <textarea
        className="code-input"
        value={code}
        onChange={handleCodeChange}
        placeholder="Paste your code here..."
        disabled={isSubmitting}
        rows={20}
        aria-label="Code input"
      />

      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      <div className="editor-actions">
        <button
          type="button"
          onClick={handleClear}
          disabled={isSubmitting || !code}
          className="btn-secondary"
        >
          Clear
        </button>
        <button
          type="submit"
          disabled={isSubmitting || !code.trim()}
          className="btn-primary"
        >
          {isSubmitting ? 'Reviewing...' : 'Review Code'}
        </button>
      </div>
    </form>
  );
}

CodeEditor.propTypes = {
  onSubmit: PropTypes.func.isRequired,
  initialCode: PropTypes.string,
  languages: PropTypes.arrayOf(PropTypes.string),
};

CodeEditor.defaultProps = {
  initialCode: '',
  languages: ['python', 'javascript', 'typescript', 'java', 'go', 'rust'],
};

export default CodeEditor;
