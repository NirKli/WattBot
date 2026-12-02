import { useState } from 'react';
import {
    Alert,
    Box,
    Button,
    Chip,
    CircularProgress,
    Dialog,
    DialogActions,
    DialogContent,
    DialogTitle,
    Stack,
    TextField,
    Tooltip,
    Typography,
} from '@mui/material';
import { WarningAmber } from '@mui/icons-material';
import { API_URL } from '../../config';
import type { ReadingReviewDialogProps } from './types';

export default function ReadingReviewDialog({ reading, onKeep, onSave, onDelete }: ReadingReviewDialogProps) {
    const [value, setValue] = useState(() => String(reading.total_kwh_consumed));
    const [busy, setBusy] = useState<'save' | 'delete' | null>(null);
    const [error, setError] = useState<string | null>(null);

    const warnings = reading.warnings ?? [];
    const uncertain = new Set(warnings.flatMap(w => w.digits ?? []));
    const parsed = Number(value);
    const isValid = value.trim() !== '' && Number.isFinite(parsed) && parsed >= 0;
    const changed = isValid && parsed !== reading.total_kwh_consumed;

    const run = async (action: 'save' | 'delete') => {
        setBusy(action);
        setError(null);
        try {
            if (action === 'save') {
                await onSave(parsed);
            } else {
                await onDelete();
            }
        } catch (e) {
            setError(e instanceof Error ? e.message : 'Something went wrong. Please try again.');
        } finally {
            setBusy(null);
        }
    };

    const imageId = reading.label_file || reading.original_file;

    return (
        <Dialog open onClose={busy ? undefined : onKeep} maxWidth="sm" fullWidth>
            <DialogTitle sx={{ display: 'flex', alignItems: 'center', gap: 1, fontSize: { xs: '1.05rem', sm: '1.25rem' } }}>
                <WarningAmber color="warning" />
                Please check this reading
            </DialogTitle>
            <DialogContent dividers>
                {/* Order matters on phones: the warning and the number to fix come first, the photo is reference. */}
                <Stack spacing={2}>
                    {warnings.map(warning => (
                        <Alert key={warning.code} severity="warning" variant="outlined">
                            {warning.message}
                        </Alert>
                    ))}

                    {reading.conf_array && reading.conf_array.length > 0 && (
                        <Box>
                            <Typography variant="caption" color="text.secondary">
                                What the model read
                            </Typography>
                            <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 0.5, mt: 0.5 }}>
                                {reading.conf_array.map((digit, index) => (
                                    <Tooltip key={index} title={`${Math.round(Number(digit.conf) * 100)}% confident`}>
                                        <Chip
                                            label={String(digit.char)}
                                            color={uncertain.has(index) ? 'warning' : 'default'}
                                            variant={uncertain.has(index) ? 'filled' : 'outlined'}
                                            sx={{ fontFamily: 'monospace', fontSize: '1.1rem', minWidth: 36 }}
                                        />
                                    </Tooltip>
                                ))}
                            </Box>
                        </Box>
                    )}

                    <TextField
                        label="Meter reading (kWh)"
                        type="number"
                        value={value}
                        onChange={e => setValue(e.target.value)}
                        error={!isValid}
                        helperText={isValid
                            ? "Fix the number if it doesn't match your meter. Corrections are kept as training data to improve the model."
                            : 'Enter a valid reading'}
                        slotProps={{ htmlInput: { step: 'any', min: 0, inputMode: 'decimal' } }}
                        fullWidth
                    />

                    {error && <Alert severity="error">{error}</Alert>}

                    {imageId && (
                        <Box
                            component="img"
                            src={`${API_URL}/monthly-consumption/file/${imageId}`}
                            alt="Detected digits"
                            sx={{
                                width: '100%', maxHeight: { xs: 180, sm: 260 }, objectFit: 'contain',
                                borderRadius: 1, bgcolor: 'action.hover',
                            }}
                        />
                    )}
                </Stack>
            </DialogContent>
            {/* Phones: "Save correction" full width on top, the two secondary actions side by side below.
                Desktop: one row. */}
            <DialogActions
                disableSpacing
                sx={{
                    px: { xs: 2, sm: 3 }, py: 2, gap: 1, flexWrap: { xs: 'wrap', sm: 'nowrap' },
                    '& > button': { whiteSpace: 'nowrap' },
                }}
            >
                <Button
                    color="error"
                    onClick={() => run('delete')}
                    disabled={busy !== null}
                    sx={{ flex: { xs: 1, sm: 'none' }, mr: { sm: 'auto' } }}
                >
                    {busy === 'delete' ? <CircularProgress size={20} /> : 'Delete & retake'}
                </Button>
                <Button onClick={onKeep} disabled={busy !== null} sx={{ flex: { xs: 1, sm: 'none' } }}>
                    Keep as is
                </Button>
                <Button
                    variant="contained"
                    onClick={() => run('save')}
                    disabled={!changed || busy !== null}
                    sx={{ order: { xs: -1, sm: 0 }, width: { xs: '100%', sm: 'auto' } }}
                >
                    {busy === 'save' ? <CircularProgress size={20} color="inherit" /> : 'Save correction'}
                </Button>
            </DialogActions>
        </Dialog>
    );
}
