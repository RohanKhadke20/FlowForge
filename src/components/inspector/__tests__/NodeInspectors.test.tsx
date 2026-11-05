import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { StartInspector } from '../panels/StartInspector';
import { SetTransformInspector } from '../panels/SetTransformInspector';
import { ConditionInspector } from '../panels/ConditionInspector';
import { MergeInspector } from '../panels/MergeInspector';
import { EndInspector } from '../panels/EndInspector';

describe('Stage 3 Node Inspectors Suite', () => {
  describe('StartInspector', () => {
    it('renders initial json payload and calls onChange when valid JSON is entered', () => {
      const onChange = vi.fn();
      render(<StartInspector config={{ default_payload: { user: 'admin' } }} onChange={onChange} />);

      const textarea = screen.getByPlaceholderText('{}');
      expect(textarea).toBeInTheDocument();
      expect(textarea).toHaveValue(JSON.stringify({ user: 'admin' }, null, 2));

      fireEvent.change(textarea, { target: { value: '{"count": 42}' } });
      expect(onChange).toHaveBeenCalledWith({ default_payload: { count: 42 } });
    });

    it('displays error message when invalid JSON is entered', () => {
      const onChange = vi.fn();
      render(<StartInspector config={{}} onChange={onChange} />);

      const textarea = screen.getByPlaceholderText('{}');
      fireEvent.change(textarea, { target: { value: 'invalid_json{' } });
      expect(screen.getByText(/not valid JSON|Invalid JSON/i)).toBeInTheDocument();
    });
  });

  describe('SetTransformInspector', () => {
    it('handles pass-through toggle and comma-separated pick/omit keys', () => {
      const onChange = vi.fn();
      render(
        <SetTransformInspector
          config={{ pass_through: true, pick_keys: ['a', 'b'], omit_keys: ['c'] }}
          onChange={onChange}
        />
      );

      const passThroughCheckbox = screen.getByRole('checkbox');
      expect(passThroughCheckbox).toBeChecked();
      fireEvent.click(passThroughCheckbox);
      expect(onChange).toHaveBeenCalledWith({ pass_through: false });

      const pickInput = screen.getByPlaceholderText('id, name, score');
      fireEvent.change(pickInput, { target: { value: 'x, y, z' } });
      expect(onChange).toHaveBeenCalledWith({ pick_keys: ['x', 'y', 'z'] });
    });
  });

  describe('ConditionInspector', () => {
    it('renders comparison operators and baseline comparison input', () => {
      const onChange = vi.fn();
      render(
        <ConditionInspector
          config={{ operator: 'eq', right_operand: 100 }}
          onChange={onChange}
        />
      );

      const select = screen.getByRole('combobox');
      expect(select).toHaveValue('eq');

      fireEvent.change(select, { target: { value: 'gt' } });
      expect(onChange).toHaveBeenCalledWith({ operator: 'gt' });

      const operandInput = screen.getByPlaceholderText('Constant value or threshold');
      fireEvent.change(operandInput, { target: { value: '250' } });
      expect(onChange).toHaveBeenCalledWith({ right_operand: 250 });
    });

    it('hides right operand input when operator is unary null/empty check', () => {
      const onChange = vi.fn();
      render(
        <ConditionInspector
          config={{ operator: 'is_null' }}
          onChange={onChange}
        />
      );

      expect(screen.queryByPlaceholderText('Constant value or threshold')).not.toBeInTheDocument();
    });
  });

  describe('MergeInspector', () => {
    it('renders strategies and displays ADR-018 warning on first_completed', () => {
      const onChange = vi.fn();
      const { rerender } = render(
        <MergeInspector config={{ policy: 'combine_keys', conflict_policy: 'fail' }} onChange={onChange} />
      );

      expect(screen.getByText('Key Collision Resolution')).toBeInTheDocument();

      rerender(
        <MergeInspector config={{ policy: 'first_completed' }} onChange={onChange} />
      );
      expect(screen.getByText(/ADR-018 Advisory/)).toBeInTheDocument();
      expect(screen.queryByText('Key Collision Resolution')).not.toBeInTheDocument();
    });
  });

  describe('EndInspector', () => {
    it('renders terminal output contract and description input', () => {
      const onChange = vi.fn();
      render(<EndInspector config={{ description: 'Terminal' }} onChange={onChange} />);

      expect(screen.getByText(/Terminal Output Contract/)).toBeInTheDocument();
      const input = screen.getByPlaceholderText('e.g. Primary Pipeline Result');
      fireEvent.change(input, { target: { value: 'Export Complete' } });
      expect(onChange).toHaveBeenCalledWith({ description: 'Export Complete' });
    });
  });
});
