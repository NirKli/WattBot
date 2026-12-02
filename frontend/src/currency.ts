const CURRENCY_SYMBOLS: Record<string, string> = {
    USD: '$',
    EUR: '€',
    GBP: '£',
    ILS: '₪',
    JPY: '¥',
    CNY: '¥',
    INR: '₹',
    BTC: '₿',
};

/** "USD" / "usd" -> "$"; unknown codes are returned as-is. */
export function getCurrencySymbol(code: string | null | undefined): string {
    if (!code) return '';
    return CURRENCY_SYMBOLS[code.toUpperCase()] ?? code;
}
