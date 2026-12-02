interface ParsedVersion {
    numbers: number[];
    prerelease: string | null;
}

function parseVersion(version: string): ParsedVersion | null {
    const match = version.trim().replace(/^v/i, '').match(/^(\d+(?:\.\d+)*)(?:-([0-9A-Za-z.-]+))?/);
    if (!match) return null;
    return { numbers: match[1].split('.').map(Number), prerelease: match[2] ?? null };
}

/**
 * True when `candidate` is a newer release than `current`.
 * "1.4.1-dev" is newer than "1.4.0" but older than "1.4.1" (a pre-release comes before its release).
 * Unparseable versions never count as newer, so a bad tag can't trigger a false notice.
 */
export function isNewerVersion(candidate: string, current: string): boolean {
    const a = parseVersion(candidate);
    const b = parseVersion(current);
    if (!a || !b) return false;

    const length = Math.max(a.numbers.length, b.numbers.length);
    for (let i = 0; i < length; i++) {
        const diff = (a.numbers[i] ?? 0) - (b.numbers[i] ?? 0);
        if (diff !== 0) return diff > 0;
    }
    if (a.prerelease === b.prerelease) return false;
    if (a.prerelease === null) return true;   // 1.4.1 > 1.4.1-dev
    if (b.prerelease === null) return false;  // 1.4.1-dev < 1.4.1
    return a.prerelease.localeCompare(b.prerelease, undefined, { numeric: true }) > 0;
}
