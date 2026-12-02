import {Box, Link, Typography} from '@mui/material';
import {useEffect, useState} from 'react';
import axios from 'axios';
import {isNewerVersion} from '../../version';

interface LatestRelease {
    version: string;
    url: string;
}

const RELEASES_API = 'https://api.github.com/repos/NirKli/WattBot/releases/latest';

export default function VersionDisplay() {
    const currentVersion = import.meta.env.VITE_APP_VERSION || '1.0.0';
    const [update, setUpdate] = useState<LatestRelease | null>(null);

    useEffect(() => {
        let cancelled = false;
        axios.get(RELEASES_API)
            .then(response => {
                const latest = String(response.data.tag_name ?? '').replace(/^v/i, '');
                if (!cancelled && isNewerVersion(latest, currentVersion)) {
                    setUpdate({version: latest, url: response.data.html_url});
                }
            })
            .catch(() => {
                // Offline or rate-limited by GitHub: just don't show an update notice.
            });
        return () => { cancelled = true; };
    }, [currentVersion]);

    return (
        <Box sx={{mt: 4, textAlign: 'center', color: 'text.secondary'}}>
            <Typography variant="body2" sx={{mb: 0.5}}>
                Version: {currentVersion}
                {update && (
                    <Link
                        href={update.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        sx={{ml: 1, color: 'warning.main', fontWeight: 'bold'}}
                    >
                        (Update available: {update.version})
                    </Link>
                )}
            </Typography>
            <Typography variant="body2">
                <a
                    href="https://github.com/NirKli/WattBot"
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{color: '#3f51b5', textDecoration: 'underline'}}
                >
                    GitHub Repository
                </a>
            </Typography>
        </Box>
    );
}
