import '@testing-library/jest-dom';

// Polyfill ResizeObserver for React Flow in Vitest / jsdom
global.ResizeObserver = class ResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
};

// Polyfill DOMMatrixReadOnly
if (typeof DOMMatrixReadOnly === 'undefined') {
  global.DOMMatrixReadOnly = class DOMMatrixReadOnly {
    m22 = 1;
  } as any;
}
