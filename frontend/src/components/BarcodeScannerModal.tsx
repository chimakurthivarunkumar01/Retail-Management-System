import React, { useEffect, useRef, useState } from 'react';
import { Camera, X } from 'lucide-react';

interface BarcodeScannerModalProps {
  open: boolean;
  onClose: () => void;
  onDetected: (barcode: string) => void;
}

export const BarcodeScannerModal: React.FC<BarcodeScannerModalProps> = ({
  open,
  onClose,
  onDetected,
}) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const [manualCode, setManualCode] = useState('');
  const [cameraError, setCameraError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    let stream: MediaStream | null = null;
    let timer: number | null = null;
    let cancelled = false;

    const startCamera = async () => {
      setCameraError(null);
      if (!navigator.mediaDevices?.getUserMedia) {
        setCameraError('Camera access is unavailable in this browser. Enter barcode manually below.');
        return;
      }
      try {
        stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: 'environment' },
        });
        if (cancelled) {
          stream.getTracks().forEach((t) => t.stop());
          return;
        }
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          await videoRef.current.play();
        }
        const Detector = (window as unknown as { BarcodeDetector?: new (opts?: unknown) => { detect: (el: HTMLVideoElement) => Promise<Array<{ rawValue: string }>> } }).BarcodeDetector;
        if (!Detector) {
          setCameraError('Live optical BarcodeDetector is not supported by this browser. Enter barcode manually below.');
          return;
        }
        const detector = new Detector({ formats: ['ean_13', 'ean_8', 'upc_a', 'code_128', 'qr_code'] });
        timer = window.setInterval(async () => {
          if (!videoRef.current || videoRef.current.readyState < 2) return;
          try {
            const codes = await detector.detect(videoRef.current);
            if (codes.length > 0 && codes[0].rawValue) {
              onDetected(codes[0].rawValue);
              onClose();
            }
          } catch {
            // ignore transient frame read errors
          }
        }, 450);
      } catch {
        setCameraError('Unable to access camera. Check permissions or enter barcode manually.');
      }
    };

    startCamera();
    return () => {
      cancelled = true;
      if (timer) window.clearInterval(timer);
      if (stream) stream.getTracks().forEach((t) => t.stop());
    };
  }, [open, onClose, onDetected]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="w-full max-w-md rounded-card bg-white dark:bg-night-panel border border-black/10 dark:border-white/10 p-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-medium flex items-center gap-2">
            <Camera className="h-5 w-5 text-periwinkle" /> Scan Product Barcode
          </h3>
          <button type="button" onClick={onClose} aria-label="Close scanner" className="opacity-70 hover:opacity-100">
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="rounded-xl overflow-hidden bg-black aspect-video mb-4 flex items-center justify-center">
          <video ref={videoRef} className="w-full h-full object-cover" muted playsInline />
        </div>

        {cameraError && (
          <p className="mb-3 text-xs text-amber-500 dark:text-amber-300">{cameraError}</p>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            if (!manualCode.trim()) return;
            onDetected(manualCode.trim());
            setManualCode('');
            onClose();
          }}
          className="flex gap-2"
        >
          <input
            type="text"
            placeholder="Or enter / scan with USB barcode gun..."
            value={manualCode}
            onChange={(e) => setManualCode(e.target.value)}
            className="flex-1 rounded-xl bg-black/5 dark:bg-night-elevated border border-black/10 dark:border-white/10 px-3.5 py-2 text-sm"
            autoFocus
          />
          <button
            type="submit"
            className="h-10 rounded-pill bg-periwinkle hover:bg-periwinkle-hover px-4 text-sm font-medium text-white"
          >
            Lookup
          </button>
        </form>
      </div>
    </div>
  );
};
