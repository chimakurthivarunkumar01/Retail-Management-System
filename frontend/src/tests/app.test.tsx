import React from 'react';
import '@testing-library/jest-dom/vitest';
import { describe, expect, it, vi, beforeEach } from 'vitest';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { LoginPage } from '../pages/LoginPage';
import { ProductsPage } from '../pages/ProductsPage';
import { InventoryPage } from '../pages/InventoryPage';
import { DashboardPage } from '../pages/DashboardPage';
import { AuthProvider } from '../contexts/AuthContext';
import { catalogService } from '../services/catalogService';
import { intelligenceService } from '../services/intelligenceService';
import * as authService from '../services/authService';

vi.mock('../services/authService', async () => {
  const actual = await vi.importActual<typeof import('../services/authService')>('../services/authService');
  return {
    ...actual,
    loginApi: vi.fn(),
    fetchCurrentUserApi: vi.fn(),
  };
});

describe('SmartRetail Frontend Core Flows', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    sessionStorage.clear();
  });

  it('validates login form and handles server error state', async () => {
    vi.mocked(authService.loginApi).mockRejectedValueOnce({
      response: { data: { error: { message: 'Invalid email or password.' } } },
    });

    render(
      <AuthProvider>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </AuthProvider>
    );

    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(screen.getByText(/enter a valid email address/i)).toBeInTheDocument();
    });

    fireEvent.change(screen.getByLabelText(/work email/i), { target: { value: 'owner@mart.in' } });
    fireEvent.change(screen.getByLabelText(/password/i), { target: { value: 'wrongpass' } });
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Invalid email or password.');
    });
  });

  it('renders products list and opens Add Product modal', async () => {
    vi.spyOn(catalogService, 'listProducts').mockResolvedValueOnce([
      {
        id: 'p1',
        shop_id: 's1',
        name: 'Five Star Chocolate',
        sku: 'CHOC-5STAR',
        barcode: '8901233001122',
        purchase_price: '14.00',
        selling_price: '20.00',
        tax_rate: '5.00',
        unit: 'pcs',
        min_stock_threshold: 10,
        max_stock_threshold: 200,
        status: 'active',
        available_stock: 45,
        created_at: '2026-12-01T00:00:00Z',
      },
    ]);
    vi.spyOn(catalogService, 'listCategories').mockResolvedValueOnce([]);
    vi.spyOn(catalogService, 'listBrands').mockResolvedValueOnce([]);
    vi.spyOn(catalogService, 'listSuppliers').mockResolvedValueOnce([]);

    render(
      <MemoryRouter>
        <ProductsPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('Five Star Chocolate')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /add product/i }));
    expect(screen.getByText(/add new product/i)).toBeInTheDocument();
  });

  it('renders inventory batches and opens Direct Stock-In modal', async () => {
    vi.spyOn(catalogService, 'listBatches').mockResolvedValueOnce([
      {
        id: 'b1',
        branch_id: 'br1',
        product_id: 'p1',
        batch_number: 'BATCH-DEC',
        qty_received: 50,
        qty_remaining: 32,
        purchase_date: '2026-12-01',
        expiry_date: '2026-12-20',
        purchase_price: '14.00',
        status: 'active',
      },
    ]);
    vi.spyOn(catalogService, 'listTransactions').mockResolvedValueOnce([]);
    vi.spyOn(catalogService, 'listProducts').mockResolvedValueOnce([
      {
        id: 'p1',
        shop_id: 's1',
        name: 'Five Star Chocolate',
        sku: 'CHOC-5STAR',
        purchase_price: '14.00',
        selling_price: '20.00',
        tax_rate: '5.00',
        unit: 'pcs',
        min_stock_threshold: 10,
        max_stock_threshold: 200,
        status: 'active',
        available_stock: 32,
        created_at: '2026-12-01T00:00:00Z',
      },
    ]);
    vi.spyOn(intelligenceService, 'listBranches').mockResolvedValueOnce([
      { id: 'br1', name: 'Main Store', code: 'MAIN', is_main: true },
    ]);
    vi.spyOn(catalogService, 'listSuppliers').mockResolvedValueOnce([]);

    render(
      <MemoryRouter>
        <InventoryPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText('BATCH-DEC')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: /direct stock-in/i }));
    expect(screen.getByText(/direct stock-in batch/i)).toBeInTheDocument();
  });

  it('loads dashboard KPIs and handles API error state gracefully', async () => {
    vi.spyOn(intelligenceService, 'getDashboard').mockRejectedValueOnce(new Error('Network down'));
    vi.spyOn(intelligenceService, 'listBranches').mockResolvedValueOnce([]);

    render(
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent(/unable to load dashboard metrics/i);
    });
  });
});
