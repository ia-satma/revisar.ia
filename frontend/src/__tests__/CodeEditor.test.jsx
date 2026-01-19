import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { CodeEditor } from '../components/CodeEditor';

describe('CodeEditor', () => {
  const mockOnSubmit = jest.fn();
  const defaultLanguages = ['python', 'javascript', 'typescript'];

  beforeEach(() => {
    mockOnSubmit.mockClear();
  });

  describe('rendering', () => {
    it('renders code editor form', () => {
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      expect(screen.getByLabelText(/code input/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/language/i)).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /review code/i })).toBeInTheDocument();
      expect(screen.getByRole('button', { name: /clear/i })).toBeInTheDocument();
    });

    it('renders language options', () => {
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const select = screen.getByLabelText(/language/i);
      expect(select).toHaveValue('python');

      defaultLanguages.forEach((lang) => {
        expect(screen.getByRole('option', { name: lang })).toBeInTheDocument();
      });
    });

    it('renders with initial code', () => {
      render(
        <CodeEditor
          onSubmit={mockOnSubmit}
          initialCode="print('hello')"
          languages={defaultLanguages}
        />
      );

      expect(screen.getByLabelText(/code input/i)).toHaveValue("print('hello')");
    });

    it('uses default languages when not provided', () => {
      render(<CodeEditor onSubmit={mockOnSubmit} />);

      expect(screen.getByRole('option', { name: 'python' })).toBeInTheDocument();
      expect(screen.getByRole('option', { name: 'javascript' })).toBeInTheDocument();
    });
  });

  describe('interactions', () => {
    it('updates code on input', async () => {
      const user = userEvent.setup();
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const textarea = screen.getByLabelText(/code input/i);
      await user.type(textarea, 'x = 1');

      expect(textarea).toHaveValue('x = 1');
    });

    it('changes language on select', async () => {
      const user = userEvent.setup();
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const select = screen.getByLabelText(/language/i);
      await user.selectOptions(select, 'javascript');

      expect(select).toHaveValue('javascript');
    });

    it('clears code on clear button click', async () => {
      const user = userEvent.setup();
      render(
        <CodeEditor
          onSubmit={mockOnSubmit}
          initialCode="some code"
          languages={defaultLanguages}
        />
      );

      const clearButton = screen.getByRole('button', { name: /clear/i });
      await user.click(clearButton);

      expect(screen.getByLabelText(/code input/i)).toHaveValue('');
    });

    it('clears error when code is entered', async () => {
      const user = userEvent.setup();
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      // Submit empty to trigger error
      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      expect(screen.getByRole('alert')).toBeInTheDocument();

      // Enter code to clear error
      const textarea = screen.getByLabelText(/code input/i);
      await user.type(textarea, 'x = 1');

      expect(screen.queryByRole('alert')).not.toBeInTheDocument();
    });
  });

  describe('form submission', () => {
    it('submits code and language on form submit', async () => {
      const user = userEvent.setup();
      mockOnSubmit.mockResolvedValue({});
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const textarea = screen.getByLabelText(/code input/i);
      await user.type(textarea, 'print("test")');

      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      await waitFor(() => {
        expect(mockOnSubmit).toHaveBeenCalledWith({
          code: 'print("test")',
          language: 'python',
        });
      });
    });

    it('shows error for empty code submission', async () => {
      const user = userEvent.setup();
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      expect(screen.getByRole('alert')).toHaveTextContent(/please enter some code/i);
      expect(mockOnSubmit).not.toHaveBeenCalled();
    });

    it('shows error for whitespace-only code', async () => {
      const user = userEvent.setup();
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const textarea = screen.getByLabelText(/code input/i);
      await user.type(textarea, '   \n\t  ');

      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      expect(screen.getByRole('alert')).toBeInTheDocument();
    });

    it('shows loading state during submission', async () => {
      const user = userEvent.setup();
      let resolveSubmit;
      mockOnSubmit.mockReturnValue(
        new Promise((resolve) => {
          resolveSubmit = resolve;
        })
      );

      render(
        <CodeEditor
          onSubmit={mockOnSubmit}
          initialCode="test"
          languages={defaultLanguages}
        />
      );

      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      expect(screen.getByRole('button', { name: /reviewing/i })).toBeDisabled();
      expect(screen.getByLabelText(/code input/i)).toBeDisabled();
      expect(screen.getByLabelText(/language/i)).toBeDisabled();

      resolveSubmit({});
      await waitFor(() => {
        expect(screen.getByRole('button', { name: /review code/i })).not.toBeDisabled();
      });
    });

    it('handles submission error', async () => {
      const user = userEvent.setup();
      mockOnSubmit.mockRejectedValue(new Error('Network error'));

      render(
        <CodeEditor
          onSubmit={mockOnSubmit}
          initialCode="test"
          languages={defaultLanguages}
        />
      );

      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      await waitFor(() => {
        expect(screen.getByRole('alert')).toHaveTextContent('Network error');
      });
    });

    it('handles submission error without message', async () => {
      const user = userEvent.setup();
      mockOnSubmit.mockRejectedValue({});

      render(
        <CodeEditor
          onSubmit={mockOnSubmit}
          initialCode="test"
          languages={defaultLanguages}
        />
      );

      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      await waitFor(() => {
        expect(screen.getByRole('alert')).toHaveTextContent(/failed to submit/i);
      });
    });
  });

  describe('button states', () => {
    it('disables submit button when code is empty', () => {
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      expect(screen.getByRole('button', { name: /review code/i })).toBeDisabled();
    });

    it('enables submit button when code is entered', async () => {
      const user = userEvent.setup();
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const textarea = screen.getByLabelText(/code input/i);
      await user.type(textarea, 'code');

      expect(screen.getByRole('button', { name: /review code/i })).not.toBeDisabled();
    });

    it('disables clear button when code is empty', () => {
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      expect(screen.getByRole('button', { name: /clear/i })).toBeDisabled();
    });

    it('enables clear button when code exists', () => {
      render(
        <CodeEditor
          onSubmit={mockOnSubmit}
          initialCode="test"
          languages={defaultLanguages}
        />
      );

      expect(screen.getByRole('button', { name: /clear/i })).not.toBeDisabled();
    });
  });

  describe('accessibility', () => {
    it('has accessible form controls', () => {
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      expect(screen.getByLabelText(/code input/i)).toBeInTheDocument();
      expect(screen.getByLabelText(/language/i)).toBeInTheDocument();
    });

    it('announces errors via alert role', async () => {
      const user = userEvent.setup();
      render(<CodeEditor onSubmit={mockOnSubmit} languages={defaultLanguages} />);

      const submitButton = screen.getByRole('button', { name: /review code/i });
      await user.click(submitButton);

      const alert = screen.getByRole('alert');
      expect(alert).toBeInTheDocument();
    });
  });
});
