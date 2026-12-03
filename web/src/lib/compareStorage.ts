/**
 * Ana sayfa ve telefon detay sayfası arasında paylaşılan karşılaştırma sepeti
 * yardımcıları (sessionStorage kalıcılığı, en fazla 4 telefon).
 */

export const COMPARE_STORAGE_KEY = "fiyat-takip-compare-keys";
export const MAX_COMPARE_ITEMS = 4;

const PRODUCT_KEY_PATTERN = /^[a-z][a-z0-9_]*$/;

export interface CompareTrayItem {
  key: string;
  label: string;
}

export function loadCompareItems(): CompareTrayItem[] {
  try {
    const raw = window.sessionStorage.getItem(COMPARE_STORAGE_KEY);
    if (!raw) {
      return [];
    }
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }
    const valid: CompareTrayItem[] = [];
    const seen = new Set<string>();
    for (const entry of parsed as unknown[]) {
      let key: string | null = null;
      let label: string | null = null;
      if (typeof entry === "string") {
        key = entry;
        label = entry;
      } else if (typeof entry === "object" && entry !== null) {
        const record = entry as Record<string, unknown>;
        if (typeof record.key === "string") {
          key = record.key;
          label = typeof record.label === "string" ? record.label : record.key;
        }
      }
      if (key && PRODUCT_KEY_PATTERN.test(key) && !seen.has(key)) {
        seen.add(key);
        valid.push({ key, label: label ?? key });
      }
      if (valid.length >= MAX_COMPARE_ITEMS) {
        break;
      }
    }
    return valid;
  } catch {
    return [];
  }
}

export function saveCompareItems(items: readonly CompareTrayItem[]): void {
  try {
    window.sessionStorage.setItem(COMPARE_STORAGE_KEY, JSON.stringify(items));
  } catch {
    // Depolama erişimi kısıtlıysa yalnızca bellek içi seçim korunur.
  }
}

export function toggleCompareItem(
  items: readonly CompareTrayItem[],
  productKey: string,
  label: string,
): CompareTrayItem[] {
  if (items.some((item) => item.key === productKey)) {
    return items.filter((item) => item.key !== productKey);
  }
  if (items.length >= MAX_COMPARE_ITEMS) {
    return [...items];
  }
  return [...items, { key: productKey, label }];
}
