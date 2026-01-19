import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ReviewResults } from '../components/ReviewResults';

describe('ReviewResults', () => {
  const mockOnFindingClick = jest.fn();

  const mockReview = {
    request_id: 'test-123',
    status: 'completed',
    score: 75,
    summary: 'Found 3 issues',
    findings: [
      {
        line_number: 10,
        message: 'Hardcoded password',
        severity: 'critical',
        rule_id: 'hardcoded_secret',
        suggestion: 'Use environment variables',
      },
      {
        line_number: 5,
        message: 'Print statement found',
        severity: 'warning',
        rule_id: 'print_statement',
        suggestion: 'Use logging instead',
      },
      {
        line_number: 15,
        message: 'TODO comment',
        severity: 'info',
        rule_id: 'todo_comment',
      },
    ],
  };

  beforeEach(() => {
    mockOnFindingClick.mockClear();
  });

  describe('rendering', () => {
    it('renders empty state when no review', () => {
      render(<ReviewResults />);

      expect(screen.getByText(/no review results yet/i)).toBeInTheDocument();
    });

    it('renders review header with score', () => {
      render(<ReviewResults review={mockReview} />);

      expect(screen.getByText('Review Results')).toBeInTheDocument();
      expect(screen.getByText(/score: 75/i)).toBeInTheDocument();
    });

    it('renders summary', () => {
      render(<ReviewResults review={mockReview} />);

      expect(screen.getByText('Found 3 issues')).toBeInTheDocument();
    });

    it('renders findings count', () => {
      render(<ReviewResults review={mockReview} />);

      expect(screen.getByText(/findings \(3\)/i)).toBeInTheDocument();
    });

    it('renders no findings message when empty', () => {
      const emptyReview = { ...mockReview, findings: [] };
      render(<ReviewResults review={emptyReview} />);

      expect(screen.getByText(/no issues found/i)).toBeInTheDocument();
    });

    it('renders findings grouped by severity', () => {
      render(<ReviewResults review={mockReview} />);

      expect(screen.getByText(/critical \(1\)/i)).toBeInTheDocument();
      expect(screen.getByText(/warning \(1\)/i)).toBeInTheDocument();
      expect(screen.getByText(/info \(1\)/i)).toBeInTheDocument();
    });

    it('renders finding details', () => {
      render(<ReviewResults review={mockReview} />);

      expect(screen.getByText('Line 10')).toBeInTheDocument();
      expect(screen.getByText('Hardcoded password')).toBeInTheDocument();
      expect(screen.getByText(/use environment variables/i)).toBeInTheDocument();
    });

    it('renders findings without suggestions', () => {
      render(<ReviewResults review={mockReview} />);

      expect(screen.getByText('TODO comment')).toBeInTheDocument();
      // The info finding has no suggestion, so no suggestion text
    });
  });

  describe('score styling', () => {
    it('applies good score class for high scores', () => {
      const highScoreReview = { ...mockReview, score: 85 };
      render(<ReviewResults review={highScoreReview} />);

      expect(screen.getByText(/score: 85/i).closest('.score')).toHaveClass(
        'score-good'
      );
    });

    it('applies warning score class for medium scores', () => {
      const mediumScoreReview = { ...mockReview, score: 65 };
      render(<ReviewResults review={mediumScoreReview} />);

      expect(screen.getByText(/score: 65/i).closest('.score')).toHaveClass(
        'score-warning'
      );
    });

    it('applies bad score class for low scores', () => {
      const lowScoreReview = { ...mockReview, score: 30 };
      render(<ReviewResults review={lowScoreReview} />);

      expect(screen.getByText(/score: 30/i).closest('.score')).toHaveClass(
        'score-bad'
      );
    });

    it('handles null score', () => {
      const nullScoreReview = { ...mockReview, score: null };
      render(<ReviewResults review={nullScoreReview} />);

      expect(screen.getByText(/score: n\/a/i)).toBeInTheDocument();
    });
  });

  describe('sorting', () => {
    it('sorts findings by severity (critical first)', () => {
      render(<ReviewResults review={mockReview} />);

      const findingItems = screen.getAllByRole('button');
      // Critical should come before warning and info
      expect(findingItems[0]).toHaveTextContent('Hardcoded password');
    });

    it('sorts findings by line number within same severity', () => {
      const reviewWithSameSeverity = {
        ...mockReview,
        findings: [
          { line_number: 20, message: 'Error 2', severity: 'error', rule_id: 'e2' },
          { line_number: 10, message: 'Error 1', severity: 'error', rule_id: 'e1' },
          { line_number: 15, message: 'Error 3', severity: 'error', rule_id: 'e3' },
        ],
      };

      render(<ReviewResults review={reviewWithSameSeverity} />);

      const lineNumbers = screen.getAllByText(/line \d+/i);
      expect(lineNumbers[0]).toHaveTextContent('Line 10');
      expect(lineNumbers[1]).toHaveTextContent('Line 15');
      expect(lineNumbers[2]).toHaveTextContent('Line 20');
    });
  });

  describe('interactions', () => {
    it('calls onFindingClick when finding is clicked', async () => {
      const user = userEvent.setup();
      render(
        <ReviewResults review={mockReview} onFindingClick={mockOnFindingClick} />
      );

      const criticalFinding = screen.getByText('Hardcoded password').closest('li');
      await user.click(criticalFinding);

      expect(mockOnFindingClick).toHaveBeenCalledWith(
        expect.objectContaining({
          message: 'Hardcoded password',
          severity: 'critical',
        })
      );
    });

    it('calls onFindingClick on Enter key press', async () => {
      render(
        <ReviewResults review={mockReview} onFindingClick={mockOnFindingClick} />
      );

      const criticalFinding = screen.getByText('Hardcoded password').closest('li');
      fireEvent.keyPress(criticalFinding, { key: 'Enter', code: 'Enter' });

      expect(mockOnFindingClick).toHaveBeenCalled();
    });

    it('does not error when onFindingClick is not provided', async () => {
      const user = userEvent.setup();
      render(<ReviewResults review={mockReview} />);

      const criticalFinding = screen.getByText('Hardcoded password').closest('li');

      // Should not throw
      await user.click(criticalFinding);
    });
  });

  describe('accessibility', () => {
    it('findings are keyboard accessible', () => {
      render(<ReviewResults review={mockReview} />);

      const findingItems = screen.getAllByRole('button');
      findingItems.forEach((item) => {
        expect(item).toHaveAttribute('tabIndex', '0');
      });
    });
  });

  describe('edge cases', () => {
    it('handles review with no findings array', () => {
      const reviewNoFindings = { ...mockReview, findings: undefined };
      render(<ReviewResults review={reviewNoFindings} />);

      expect(screen.getByText(/findings \(0\)/i)).toBeInTheDocument();
    });

    it('handles review with no summary', () => {
      const reviewNoSummary = { ...mockReview, summary: null };
      render(<ReviewResults review={reviewNoSummary} />);

      expect(screen.queryByText('Found 3 issues')).not.toBeInTheDocument();
    });

    it('handles very long messages', () => {
      const longMessageReview = {
        ...mockReview,
        findings: [
          {
            line_number: 1,
            message: 'A'.repeat(500),
            severity: 'error',
            rule_id: 'long',
          },
        ],
      };

      render(<ReviewResults review={longMessageReview} />);

      expect(screen.getByText('A'.repeat(500))).toBeInTheDocument();
    });

    it('handles special characters in messages', () => {
      const specialCharReview = {
        ...mockReview,
        findings: [
          {
            line_number: 1,
            message: '<script>alert("xss")</script>',
            severity: 'warning',
            rule_id: 'special',
          },
        ],
      };

      render(<ReviewResults review={specialCharReview} />);

      // Should be escaped/safe
      expect(
        screen.getByText('<script>alert("xss")</script>')
      ).toBeInTheDocument();
    });
  });
});
