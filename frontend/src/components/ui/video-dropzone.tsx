import { useRef, useState } from "react";
import { Film, UploadCloud } from "lucide-react";
import { cn } from "../../lib/utils";

interface VideoDropzoneProps {
  file: File | null;
  onFileSelect: (file: File | null) => void;
  disabled?: boolean;
}

export function VideoDropzone({ file, onFileSelect, disabled }: VideoDropzoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);

  const handleDrop = (e: React.DragEvent<HTMLButtonElement>) => {
    e.preventDefault();
    setDragging(false);
    if (disabled) return;
    const dropped = e.dataTransfer.files?.[0];
    if (dropped && (dropped.type.startsWith("video/") || dropped.name.toLowerCase().endsWith(".mp4"))) {
      onFileSelect(dropped);
    }
  };

  return (
    <div className="w-full">
      <input
        ref={inputRef}
        type="file"
        accept="video/mp4,video/*"
        className="sr-only"
        disabled={disabled}
        onChange={(e) => onFileSelect(e.target.files?.[0] ?? null)}
      />
      <button
        type="button"
        disabled={disabled}
        onClick={() => inputRef.current?.click()}
        onDragOver={(e) => {
          e.preventDefault();
          if (!disabled) setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
        className={cn(
          "w-full rounded-lg border border-dashed px-4 py-5 text-left flex items-center gap-3.5 cursor-pointer",
          "transition-[border-color,background-color] duration-150",
          "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#22C55E]/70",
          dragging
            ? "border-[#22C55E] bg-[#0F2A1A]/50"
            : "border-[#2D3746] bg-[#0E1216] hover:border-[#435166] hover:bg-[#141A21]",
          disabled && "opacity-50 pointer-events-none"
        )}
      >
        <div className="h-10 w-10 rounded-lg bg-[#171D25] border border-[#252F3D] flex items-center justify-center shrink-0">
          {file ? (
            <Film className="h-5 w-5 text-[#22C55E]" strokeWidth={1.75} aria-hidden="true" />
          ) : (
            <UploadCloud className="h-5 w-5 text-[#9AA7B8]" strokeWidth={1.75} aria-hidden="true" />
          )}
        </div>
        <div className="min-w-0 flex-1">
          {file ? (
            <>
              <p className="text-sm font-medium text-[#E6ECF2] truncate">{file.name}</p>
              <p className="text-xs text-[#9AA7B8] tabular-nums">
                {(file.size / (1024 * 1024)).toFixed(2)} MB — clique para trocar arquivo
              </p>
            </>
          ) : (
            <>
              <p className="text-sm font-medium text-[#E6ECF2]">
                Arraste um clipe .mp4 ou clique para selecionar
              </p>
              <p className="text-xs text-[#9AA7B8]">
                Processado localmente na sua GPU com RF-DETR-nano (Apache 2.0)
              </p>
            </>
          )}
        </div>
      </button>
    </div>
  );
}
