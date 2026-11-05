import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { AppLayout } from '../AppLayout';

describe('AppLayout Component', () => {
  it('renders the technical desktop layout with sidebar, toolbar and workspace', () => {
    render(<AppLayout />);
    expect(screen.getByTestId('app-layout')).toBeInTheDocument();
    expect(screen.getByTestId('graph-canvas')).toBeInTheDocument();
    expect(screen.getByText('Node Configuration')).toBeInTheDocument();
    expect(screen.getByText('Save')).toBeInTheDocument();
    expect(screen.getByText('Add Node')).toBeInTheDocument();
  });
});
