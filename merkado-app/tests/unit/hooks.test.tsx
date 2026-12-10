import { act, renderHook, waitFor } from '@testing-library/react';
import type { ReactNode } from 'react';
import { beforeEach, describe, expect, it } from 'vitest';
import { I18nProvider } from '../../src/components/I18nProvider';
import { useClockCheck } from '../../src/hooks/useClockCheck';
import { useProducts } from '../../src/hooks/useProducts';
import { useTodaySales } from '../../src/hooks/useTodaySales';
import { db } from '../../src/lib/db';
import { manilaDate } from '../../src/lib/time';

function wrapper({ children }: { children: ReactNode }) {
  return <I18nProvider>{children}</I18nProvider>;
}

beforeEach(async () => {
  await db.outbox.clear();
  await db.products.clear();
  await db.todaySales.clear();
  await db.meta.clear();
});

describe('useTodaySales', () => {
  it('excludes yesterday server/outbox sales and rejected outbox rows from today totals', async () => {
    const today = manilaDate();
    const yesterday = manilaDate(new Date(Date.now() - 24 * 60 * 60 * 1000));

    await db.products.bulkPut([
      { product_id: 1, product: 'Kape', unit: 'pc', pack_multiplier: 1, price: 10, sort_order: 1, active: true },
      { product_id: 2, product: 'Tinapay', unit: 'pc', pack_multiplier: 1, price: 25, sort_order: 2, active: true },
    ]);

    await db.todaySales.bulkPut([
      {
        trans_id: 'S-YESTERDAY',
        sale_date: yesterday,
        sale_time: '21:00:00',
        payment: 'Cash',
        voided: false,
        items: [{ product_id: 2, qty: 10, unit_price: 25 }], // 250 — must NOT appear today
      },
      {
        trans_id: 'S-TODAY-SYNCED',
        sale_date: today,
        sale_time: '08:00:00',
        payment: 'Cash',
        voided: false,
        items: [{ product_id: 1, qty: 2, unit_price: 10 }], // 20
      },
    ]);

    await db.outbox.bulkAdd([
      {
        event: {
          id: 'S-TODAY-PENDING',
          type: 'sale',
          date: today,
          time: '09:00:00',
          device_id: 'phone-1',
          payment: 'GCash',
          items: [{ product_id: 2, qty: 1, unit_price: 25 }], // 25
        },
        status: 'pending',
        attempts: 0,
        created_at: 1000,
      },
      {
        event: {
          id: 'S-TODAY-REJECTED',
          type: 'sale',
          date: today,
          time: '09:05:00',
          device_id: 'phone-1',
          payment: 'Cash',
          items: [{ product_id: 2, qty: 4, unit_price: 25 }], // 100 — rejected, must NOT count
        },
        status: 'rejected',
        reason: 'product not active',
        attempts: 1,
        created_at: 2000,
      },
      {
        event: {
          id: 'S-YESTERDAY-PENDING',
          type: 'sale',
          date: yesterday,
          time: '22:00:00',
          device_id: 'phone-1',
          payment: 'Utang',
          items: [{ product_id: 1, qty: 5, unit_price: 10 }], // 50 — yesterday, must NOT count
        },
        status: 'pending',
        attempts: 0,
        created_at: 500,
      },
      {
        // A rejected void must NOT hide S-TODAY-SYNCED.
        event: {
          id: 'E-VOID-REJECTED',
          type: 'void',
          date: today,
          time: '09:10:00',
          device_id: 'phone-1',
          trans_id: 'S-TODAY-SYNCED',
        },
        status: 'rejected',
        reason: 'sale not found',
        attempts: 1,
        created_at: 3000,
      },
    ]);

    const { result } = renderHook(() => useTodaySales());

    await waitFor(() => {
      expect(result.current.sales).toHaveLength(2);
    });

    expect(result.current.sales.map((s) => s.trans_id)).toEqual(['S-TODAY-PENDING', 'S-TODAY-SYNCED']);
    expect(result.current.totalPeso).toBe(45);
    expect(result.current.totalUnits).toBe(3);
  });
});

describe('useClockCheck', () => {
  it('warns when a newer pending outbox sale has an earlier timestamp than an earlier pending sale', async () => {
    await db.outbox.bulkAdd([
      {
        event: {
          id: 'S-1',
          type: 'sale',
          date: '2026-12-10',
          time: '10:00:00',
          device_id: 'phone-1',
          payment: 'Cash',
          items: [{ product_id: 1, qty: 1, unit_price: 10 }],
        },
        status: 'pending',
        attempts: 0,
        created_at: 1000,
      },
      {
        event: {
          id: 'S-2',
          type: 'sale',
          date: '2026-12-10',
          time: '09:00:00',
          device_id: 'phone-1',
          payment: 'Cash',
          items: [{ product_id: 1, qty: 1, unit_price: 10 }],
        },
        status: 'pending',
        attempts: 0,
        created_at: 2000,
      },
    ]);

    const { result } = renderHook(() => useClockCheck(), { wrapper });

    await waitFor(() => {
      expect(result.current.warning).toBeTruthy();
    });
  });

  it('does not warn when only an older rejected sale sits in the outbox', async () => {
    await db.todaySales.put({
      trans_id: 'S-SERVER',
      sale_date: '2026-12-10',
      sale_time: '12:00:00',
      payment: 'Cash',
      voided: false,
      items: [{ product_id: 1, qty: 1, unit_price: 10 }],
    });
    await db.outbox.add({
      event: {
        id: 'S-OLD-REJECTED',
        type: 'sale',
        date: '2026-12-09',
        time: '08:00:00',
        device_id: 'phone-1',
        payment: 'Cash',
        items: [{ product_id: 1, qty: 1, unit_price: 10 }],
      },
      status: 'rejected',
      reason: 'product not active',
      attempts: 1,
      created_at: 500,
    });

    const { result } = renderHook(() => useClockCheck(), { wrapper });
    await act(async () => {
      await new Promise((r) => setTimeout(r, 30));
    });
    expect(result.current.warning).toBeNull();
  });
});

describe('useProducts', () => {
  it('hydrates lastRefreshed from persisted db.meta', async () => {
    const ts = 1765350000000;
    await db.meta.put({ key: 'products_refreshed_at', value: ts });

    const { result } = renderHook(() => useProducts());

    await waitFor(() => {
      expect(result.current.lastRefreshed).toBe(ts);
    });
  });
});
