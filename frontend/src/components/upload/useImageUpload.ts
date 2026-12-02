import { useState, useEffect } from 'react';
import { API_URL } from '../../config';
import type { MonthlyConsumption } from './types';
import { getCurrencySymbol } from '../../currency';

export function useImageUpload() {
    const [file, setFile] = useState<File | null>(null);
    const [previewUrl, setPreviewUrl] = useState<string | null>(null);
    const [isUploading, setIsUploading] = useState(false);
    const [latestReading, setLatestReading] = useState<MonthlyConsumption | null>(null);
    const [lastUpdateAt, setLastUpdateAt] = useState<string | null>(null);
    const [currency, setCurrency] = useState('USD');
    const [cropDialogOpen, setCropDialogOpen] = useState(false);
    const [imageToCrop, setImageToCrop] = useState<string | null>(null);
    const [showFinalErrorDialog, setShowFinalErrorDialog] = useState(false);
    const [errorMessage, setErrorMessage] = useState<string | null>(null);
    const [showErrorAlert, setShowErrorAlert] = useState(false);
    const [readingToReview, setReadingToReview] = useState<MonthlyConsumption | null>(null);

    useEffect(() => {
        const handleCurrencyChange = (e: Event) => {
            const customEvent = e as CustomEvent<{ currency: string }>;
            if (customEvent.detail && typeof customEvent.detail.currency === 'string') {
                setCurrency(customEvent.detail.currency);
            }
        };

        window.addEventListener('currencyChange', handleCurrencyChange as EventListener);
        return () => {
            window.removeEventListener('currencyChange', handleCurrencyChange as EventListener);
        };
    }, []);

    const fetchSettings = async () => {
        try {
            const response = await fetch(`${API_URL}/settings`);
            const data = await response.json();
            setCurrency(data.currency);
        } catch (error) {
            console.error('Error fetching settings:', error);
        }
    };

    const handleFile = (file: File) => {
        if (file.type.startsWith('image/')) {
            setFile(file);
            const reader = new FileReader();
            reader.onloadend = () => {
                setPreviewUrl(reader.result as string);
            };
            reader.readAsDataURL(file);
        }
    };

    const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
        if (e.target.files && e.target.files[0]) {
            handleFile(e.target.files[0]);
        }
    };

    const handleDragOver = (e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
    };

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault();
        e.stopPropagation();
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleFile(e.dataTransfer.files[0]);
        }
    };

    const handleUpload = async () => {
        if (!file) return;

        setIsUploading(true);
        // Clear any previous errors
        setErrorMessage(null);
        setShowErrorAlert(false);
        
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch(`${API_URL}/monthly-consumption`, {
                method: 'POST',
                body: formData,
            });

            if (response.status === 422) {
                // Open crop dialog with preview image
                if (previewUrl) {
                    setImageToCrop(previewUrl);
                    setCropDialogOpen(true);
                }
                throw new Error('422: Meter not detected. Please crop the meter area.');
            }

            if (response.status === 409) {
                // Handle conflict - reading already exists
                const errorData = await response.json().catch(() => ({}));
                const message = errorData.detail || 'A reading for this month already exists. Check the History tab to view or edit your existing reading.';
                setErrorMessage(message);
                setShowErrorAlert(true);
                return;
            }

            if (!response.ok) {
                throw new Error('Upload failed');
            }

            // Capture the "user uploaded at" time from the client OS/browser clock.
            setLastUpdateAt(new Date().toISOString());
            setFile(null);
            setPreviewUrl(null);
            await reviewIfNeeded(response);
            fetchLatestReading();
        } catch (error) {
            console.error('Error uploading file:', error);
            const errorMessage = error instanceof Error ? error.message : 'Unknown error';
            if (!errorMessage.includes('422:') && !errorMessage.includes('409:')) {
                setErrorMessage('An unexpected error occurred during upload. Please try again.');
                setShowErrorAlert(true);
            }
        } finally {
            setIsUploading(false);
        }
    };

    // Handler for when cropping is complete
    const handleCropComplete = async (croppedBlob: Blob) => {
        setCropDialogOpen(false);
        
        // Use the original filename or a default one
        const fileName = file?.name || 'cropped.jpg';
        
        // Update state
        setFile(null); // Clear file, since we're uploading directly
        
        // Create preview
        const reader = new FileReader();
        reader.onloadend = () => {
            setPreviewUrl(reader.result as string);
        };
        reader.readAsDataURL(croppedBlob);

        // Upload the cropped blob as a file
        setIsUploading(true);
        // Clear any previous errors
        setErrorMessage(null);
        setShowErrorAlert(false);
        
        const formData = new FormData();
        formData.append('file', croppedBlob, fileName);
        console.log('Uploading cropped blob as file:', croppedBlob, 'with name:', fileName);
        try {
            const response = await fetch(`${API_URL}/monthly-consumption`, {
                method: 'POST',
                body: formData,
            });

            if (response.status === 422) {
                // It failed again. Show the final error dialog.
                setShowFinalErrorDialog(true);
                setFile(null);
                setPreviewUrl(null);
                return;
            }

            if (response.status === 409) {
                // Handle conflict - reading already exists
                const errorData = await response.json().catch(() => ({}));
                const message = errorData.detail || 'A reading for this month already exists. Check the History tab to view or edit your existing reading.';
                setErrorMessage(message);
                setShowErrorAlert(true);
                setFile(null);
                setPreviewUrl(null);
                return;
            }

            if (!response.ok) {
                // For other errors, you might want a generic error message
                setShowFinalErrorDialog(true);
                console.error('Upload failed after cropping with status:', response.status);
                return;
            }

            // Capture the "user uploaded at" time from the client OS/browser clock.
            setLastUpdateAt(new Date().toISOString());
            setFile(null);
            setPreviewUrl(null);
            await reviewIfNeeded(response);
            fetchLatestReading();
        } catch (error) {
            console.error('Error uploading cropped file:', error);
            setShowFinalErrorDialog(true);
        } finally {
            setIsUploading(false);
        }
    };

    const reviewIfNeeded = async (response: Response) => {
        const saved: MonthlyConsumption | null = await response.json().catch(() => null);
        if (saved?._id && saved.warnings && saved.warnings.length > 0) {
            setReadingToReview(saved);
        }
    };

    const handleReviewKeep = () => {
        setReadingToReview(null);
    };

    const handleReviewSave = async (totalKwh: number) => {
        if (!readingToReview?._id) return;
        const { warnings: _warnings, ...reading } = readingToReview;
        void _warnings;
        const response = await fetch(`${API_URL}/monthly-consumption/${readingToReview._id}`, {
            method: 'PUT',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ ...reading, total_kwh_consumed: totalKwh }),
        });
        if (!response.ok) {
            throw new Error('Could not save the correction. Please try again.');
        }
        setReadingToReview(null);
        fetchLatestReading();
    };

    const handleReviewDelete = async () => {
        if (!readingToReview?._id) return;
        const response = await fetch(`${API_URL}/monthly-consumption/${readingToReview._id}`, { method: 'DELETE' });
        if (!response.ok) {
            throw new Error('Could not delete the reading. Please try again.');
        }
        setReadingToReview(null);
        setLastUpdateAt(null);
        fetchLatestReading();
    };

    const handleCropDialogClose = () => {
        setCropDialogOpen(false);
    };

    const handleFinalErrorDialogClose = () => {
        setShowFinalErrorDialog(false);
    };

    const handleErrorAlertClose = () => {
        setShowErrorAlert(false);
        setErrorMessage(null);
    };

    const fetchLatestReading = async () => {
        try {
            const response = await fetch(`${API_URL}/monthly-consumption/latest`);
            if (response.status === 404) {
                // No readings available yet
                setLatestReading(null);
                return;
            }
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            const data = await response.json();
            setLatestReading(data);
        } catch (error) {
            console.error('Error fetching latest reading:', error);
            setLatestReading(null);
        }
    };

    useEffect(() => {
        // eslint-disable-next-line react-hooks/set-state-in-effect
        fetchSettings();
        fetchLatestReading();
    }, []);

    // Format timestamp for display using user's OS/browser locale (no milliseconds).
    const formatDate = (dateStr?: string) => {
        if (!dateStr) return 'Not available';
        try {
            const date = new Date(dateStr);
            if (isNaN(date.getTime())) return 'Invalid date';

            const mm = String(date.getMonth() + 1).padStart(2, '0');
            const dd = String(date.getDate()).padStart(2, '0');
            const yyyy = date.getFullYear();
            const datePart = `${yyyy}-${mm}-${dd}`;

            const timePart = new Intl.DateTimeFormat(undefined, {
                hour: '2-digit',
                minute: '2-digit',
                second: '2-digit',
                hour12: false,
            }).format(date);

            return `${datePart} ${timePart}`;
        } catch {
            return 'Invalid date';
        }
    };

    return {
        file,
        previewUrl,
        isUploading,
        latestReading,
        lastUpdateAt,
        currency,
        handleFileSelect,
        handleDragOver,
        handleDrop,
        handleUpload,
        formatDate,
        getCurrencySymbol,
        // Cropping
        cropDialogOpen,
        imageToCrop,
        handleCropComplete,
        handleCropDialogClose,
        // Final Error
        showFinalErrorDialog,
        handleFinalErrorDialogClose,
        // Error Alert
        errorMessage,
        showErrorAlert,
        handleErrorAlertClose,
        // Reading review
        readingToReview,
        handleReviewKeep,
        handleReviewSave,
        handleReviewDelete,
        setFile,
        setPreviewUrl,
    };
} 