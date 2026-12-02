import { useEffect, useState } from 'react';
import axios from 'axios';
import {
    Alert,
    Box,
    Button,
    CircularProgress,
    Dialog,
    DialogActions,
    DialogContent,
    DialogTitle,
    Stack,
    Typography,
} from '@mui/material';
import { Download, GitHub, Psychology } from '@mui/icons-material';
import { API_URL } from '../../config';

export const TRAINING_DATA_ISSUE_URL = 'https://github.com/NirKli/WattBot/issues/new?template=training-data.yml';

interface TrainingDataSummary {
    corrected: number;
    ready: number;
    needs_annotation: number;
}

interface ImproveModelDialogProps {
    open: boolean;
    onClose: () => void;
    onDownload: () => Promise<string | null>;
}

function Step({ number, title, children }: { number: number; title: string; children: React.ReactNode }) {
    return (
        <Box sx={{ display: 'flex', gap: 1.5 }}>
            <Box sx={{
                flexShrink: 0, width: 28, height: 28, borderRadius: '50%', bgcolor: 'primary.main',
                color: 'primary.contrastText', display: 'flex', alignItems: 'center', justifyContent: 'center',
                fontWeight: 700, fontSize: 14,
            }}>
                {number}
            </Box>
            <Box sx={{ flex: 1 }}>
                <Typography variant="subtitle2" gutterBottom>{title}</Typography>
                {children}
            </Box>
        </Box>
    );
}

export default function ImproveModelDialog({ open, onClose, onDownload }: ImproveModelDialogProps) {
    const [summary, setSummary] = useState<TrainingDataSummary | null>(null);
    const [loadError, setLoadError] = useState(false);
    const [downloading, setDownloading] = useState(false);
    const [downloaded, setDownloaded] = useState(false);
    const [downloadError, setDownloadError] = useState<string | null>(null);

    useEffect(() => {
        if (!open) return;
        let cancelled = false;
        axios.get<TrainingDataSummary>(`${API_URL}/monthly-consumptions/training-data/summary`)
            .then(response => { if (!cancelled) { setSummary(response.data); setLoadError(false); } })
            .catch(() => { if (!cancelled) setLoadError(true); });
        return () => { cancelled = true; };
    }, [open]);

    const handleDownload = async () => {
        setDownloading(true);
        setDownloadError(null);
        const error = await onDownload();
        setDownloading(false);
        if (error) {
            setDownloadError(error);
        } else {
            setDownloaded(true);
        }
    };

    const nothingYet = summary !== null && summary.corrected === 0;

    return (
        <Dialog open={open} onClose={onClose} maxWidth="sm" fullWidth>
            <DialogTitle sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                <Psychology color="primary" />
                Help improve WattBot
            </DialogTitle>
            <DialogContent dividers>
                <Stack spacing={2.5}>
                    <Typography variant="body2" color="text.secondary">
                        Every time you fix a reading WattBot got wrong, that photo becomes an example the model can
                        learn from. Share your examples and a future WattBot version will read meters like yours
                        more accurately — you get it with your normal update.
                    </Typography>

                    {summary === null && !loadError && (
                        <Box sx={{ display: 'flex', justifyContent: 'center', py: 1 }}><CircularProgress size={24} /></Box>
                    )}
                    {loadError && (
                        <Alert severity="error">Couldn't check your corrected readings. Please try again.</Alert>
                    )}

                    {nothingYet && (
                        <Alert severity="info">
                            You haven't corrected any readings yet. When WattBot misreads your meter, fix the number —
                            right after uploading, or later with <strong>Edit</strong> in this history — and it will
                            show up here.
                        </Alert>
                    )}

                    {summary !== null && summary.corrected > 0 && (
                        <>
                            <Alert severity="success">
                                You've corrected <strong>{summary.corrected}</strong> reading{summary.corrected === 1 ? '' : 's'}.
                                {summary.needs_annotation > 0 && (
                                    <> {summary.needs_annotation === 1
                                        ? '1 of them needs a bit of extra work from the maintainers (the model missed a digit)'
                                        : `${summary.needs_annotation} of them need a bit of extra work from the maintainers (the model missed digits)`}
                                        {' '}— that's fine, send {summary.needs_annotation === 1 ? 'it' : 'them'} anyway.</>
                                )}
                            </Alert>

                            <Step number={1} title="Download your training data">
                                <Button
                                    variant="contained"
                                    startIcon={downloading ? <CircularProgress size={16} color="inherit" /> : <Download />}
                                    onClick={handleDownload}
                                    disabled={downloading}
                                    size="small"
                                >
                                    {downloaded ? 'Download again' : 'Download ZIP'}
                                </Button>
                                {downloadError && <Alert severity="error" sx={{ mt: 1 }}>{downloadError}</Alert>}
                                <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 1 }}>
                                    Contains only the meter photos you corrected and the numbers you fixed them to.
                                </Typography>
                            </Step>

                            <Step number={2} title="Share it on GitHub">
                                <Button
                                    variant="outlined"
                                    startIcon={<GitHub />}
                                    href={TRAINING_DATA_ISSUE_URL}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    size="small"
                                >
                                    Open the sharing form
                                </Button>
                                <Typography variant="caption" color="text.secondary" component="p" sx={{ mt: 1 }}>
                                    Drag the ZIP into the form and submit. You'll need a free GitHub account.
                                </Typography>
                            </Step>

                            <Alert severity="warning" variant="outlined">
                                Shared photos are public. Before sharing, make sure they show only the meter and
                                nothing private.
                            </Alert>
                        </>
                    )}
                </Stack>
            </DialogContent>
            <DialogActions>
                <Button onClick={onClose}>Close</Button>
            </DialogActions>
        </Dialog>
    );
}
