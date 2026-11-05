import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { PythonScriptInspector } from '../panels/PythonScriptInspector';
import { JavaScriptScriptInspector } from '../panels/JavaScriptScriptInspector';
import { apiClient } from '../../../services/api';

describe('Stage 4 Script Inspectors Suite', () => {
  describe('PythonScriptInspector', () => {
    it('renders script editor, entrypoint, and timeout inputs', () => {
      const onChange = vi.fn();
      render(
        <PythonScriptInspector
          config={{
            code: 'def main(inputs):\n    return {"val": 1}',
            entrypoint: 'main',
            timeout_seconds: 5.0,
          }}
          onChange={onChange}
        />
      );

      expect(screen.getByTestId('python-script-inspector')).toBeInTheDocument();
      expect(screen.getByDisplayValue(/def main\(inputs\):/)).toBeInTheDocument();
      expect(screen.getByDisplayValue('main')).toBeInTheDocument();
      expect(screen.getByDisplayValue('5')).toBeInTheDocument();
    });

    it('updates code and calls onChange when edited', () => {
      const onChange = vi.fn();
      render(
        <PythonScriptInspector
          config={{
            code: '',
            entrypoint: 'main',
            timeout_seconds: 5.0,
          }}
          onChange={onChange}
        />
      );

      const textarea = screen.getByPlaceholderText('def main(inputs): ...');
      fireEvent.change(textarea, { target: { value: 'def main(inputs):\n    return {"ok": True}' } });
      expect(onChange).toHaveBeenCalledWith(
        expect.objectContaining({
          code: 'def main(inputs):\n    return {"ok": True}',
          entrypoint: 'main',
        })
      );
    });

    it('applies starter template when clicked', () => {
      const onChange = vi.fn();
      render(
        <PythonScriptInspector
          config={{ code: '', entrypoint: 'main' }}
          onChange={onChange}
        />
      );

      const mathButton = screen.getByRole('button', { name: 'Math' });
      fireEvent.click(mathButton);
      expect(onChange).toHaveBeenCalledWith(
        expect.objectContaining({
          code: expect.stringContaining('Numerical computation example'),
        })
      );
    });

    it('triggers code validation and displays success message', async () => {
      const spy = vi.spyOn(apiClient, 'validateScript').mockResolvedValueOnce({
        valid: true,
        errors: [],
      });

      render(
        <PythonScriptInspector
          config={{
            code: 'def main(inputs):\n    return {}',
            entrypoint: 'main',
          }}
          onChange={vi.fn()}
        />
      );

      const validateButton = screen.getByRole('button', { name: /Validate AST/i });
      fireEvent.click(validateButton);

      await waitFor(() => {
        expect(spy).toHaveBeenCalledWith('python', 'def main(inputs):\n    return {}', 'main');
        expect(screen.getByText('Script AST and syntax are valid.')).toBeInTheDocument();
      });
    });

    it('displays error badge when script validation fails', async () => {
      vi.spyOn(apiClient, 'validateScript').mockResolvedValueOnce({
        valid: false,
        errors: ["Import of forbidden module 'os' is prohibited."],
      });

      render(
        <PythonScriptInspector
          config={{
            code: 'import os\ndef main(inputs):\n    return {}',
            entrypoint: 'main',
          }}
          onChange={vi.fn()}
        />
      );

      const validateButton = screen.getByRole('button', { name: /Validate AST/i });
      fireEvent.click(validateButton);

      await waitFor(() => {
        expect(screen.getByText("Import of forbidden module 'os' is prohibited.")).toBeInTheDocument();
      });
    });
  });

  describe('JavaScriptScriptInspector', () => {
    it('renders JS editor, entrypoint, and starter templates', () => {
      const onChange = vi.fn();
      render(
        <JavaScriptScriptInspector
          config={{
            code: 'function main(inputs) { return {}; }',
            entrypoint: 'main',
            timeout_seconds: 3.0,
          }}
          onChange={onChange}
        />
      );

      expect(screen.getByTestId('javascript-script-inspector')).toBeInTheDocument();
      expect(screen.getByDisplayValue(/function main\(inputs\)/)).toBeInTheDocument();
      expect(screen.getByDisplayValue('main')).toBeInTheDocument();
      expect(screen.getByDisplayValue('3')).toBeInTheDocument();
    });

    it('triggers JS code validation and displays error badge on rejection', async () => {
      vi.spyOn(apiClient, 'validateScript').mockResolvedValueOnce({
        valid: false,
        errors: ["Access to 'process' global is forbidden."],
      });

      render(
        <JavaScriptScriptInspector
          config={{
            code: 'function main(inputs) { process.exit(1); }',
            entrypoint: 'main',
          }}
          onChange={vi.fn()}
        />
      );

      const validateButton = screen.getByRole('button', { name: /Validate Code/i });
      fireEvent.click(validateButton);

      await waitFor(() => {
        expect(screen.getByText("Access to 'process' global is forbidden.")).toBeInTheDocument();
      });
    });
  });
});
