import React, { useMemo } from 'react';
import PropTypes from 'prop-types';

/**
 * Displays the results of a code review.
 */
export function ReviewResults({ review, onFindingClick }) {
  const severityOrder = ['critical', 'error', 'warning', 'info'];

  const sortedFindings = useMemo(() => {
    if (!review?.findings) return [];

    return [...review.findings].sort((a, b) => {
      const aIndex = severityOrder.indexOf(a.severity);
      const bIndex = severityOrder.indexOf(b.severity);
      if (aIndex !== bIndex) return aIndex - bIndex;
      return a.line_number - b.line_number;
    });
  }, [review?.findings]);

  const findingsBySeverity = useMemo(() => {
    const grouped = {};
    for (const finding of sortedFindings) {
      if (!grouped[finding.severity]) {
        grouped[finding.severity] = [];
      }
      grouped[finding.severity].push(finding);
    }
    return grouped;
  }, [sortedFindings]);

  if (!review) {
    return <div className="review-results empty">No review results yet</div>;
  }

  const getScoreClass = (score) => {
    if (score >= 80) return 'score-good';
    if (score >= 50) return 'score-warning';
    return 'score-bad';
  };

  const getSeverityIcon = (severity) => {
    const icons = {
      critical: '🔴',
      error: '🟠',
      warning: '🟡',
      info: '🔵',
    };
    return icons[severity] || '⚪';
  };

  return (
    <div className="review-results">
      <div className="review-header">
        <h2>Review Results</h2>
        <div className={`score ${getScoreClass(review.score)}`}>
          Score: {review.score?.toFixed(0) ?? 'N/A'}
        </div>
      </div>

      {review.summary && (
        <div className="review-summary">
          <pre>{review.summary}</pre>
        </div>
      )}

      <div className="findings-section">
        <h3>Findings ({sortedFindings.length})</h3>

        {sortedFindings.length === 0 ? (
          <p className="no-findings">No issues found. Great job!</p>
        ) : (
          <div className="findings-list">
            {severityOrder.map((severity) => {
              const findings = findingsBySeverity[severity];
              if (!findings?.length) return null;

              return (
                <div key={severity} className={`severity-group severity-${severity}`}>
                  <h4>
                    {getSeverityIcon(severity)} {severity.toUpperCase()} ({findings.length})
                  </h4>
                  <ul>
                    {findings.map((finding, index) => (
                      <li
                        key={`${finding.rule_id}-${finding.line_number}-${index}`}
                        className="finding-item"
                        onClick={() => onFindingClick?.(finding)}
                        role="button"
                        tabIndex={0}
                        onKeyPress={(e) => {
                          if (e.key === 'Enter') onFindingClick?.(finding);
                        }}
                      >
                        <span className="finding-line">Line {finding.line_number}</span>
                        <span className="finding-message">{finding.message}</span>
                        {finding.suggestion && (
                          <span className="finding-suggestion">
                            💡 {finding.suggestion}
                          </span>
                        )}
                      </li>
                    ))}
                  </ul>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}

ReviewResults.propTypes = {
  review: PropTypes.shape({
    request_id: PropTypes.string,
    status: PropTypes.string,
    score: PropTypes.number,
    summary: PropTypes.string,
    findings: PropTypes.arrayOf(
      PropTypes.shape({
        line_number: PropTypes.number.isRequired,
        message: PropTypes.string.isRequired,
        severity: PropTypes.oneOf(['info', 'warning', 'error', 'critical']).isRequired,
        rule_id: PropTypes.string.isRequired,
        suggestion: PropTypes.string,
      })
    ),
  }),
  onFindingClick: PropTypes.func,
};

export default ReviewResults;
