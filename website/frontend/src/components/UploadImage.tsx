import { forwardRef, useImperativeHandle, useRef, useState } from 'react'

import { DEFAULT_MAX_IMAGE_BYTES, formatBytes } from '../api/client'

export interface UploadImageHandle {
  getDataUrl: () => string
  clear: () => void
}

interface UploadImageProps {
  onImageChange: (hasImage: boolean) => void
  disabled?: boolean
  // From the backend's /api/limits, so users see the message before uploading.
  maxBytes?: number
}

const UploadImage = forwardRef<UploadImageHandle, UploadImageProps>(function UploadImage(
  { onImageChange, disabled = false, maxBytes = DEFAULT_MAX_IMAGE_BYTES },
  ref,
) {
  const [preview, setPreview] = useState<string | null>(null)
  const [fileError, setFileError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  useImperativeHandle(ref, () => ({
    getDataUrl: () => preview ?? '',
    clear: () => {
      setPreview(null)
      setFileError(null)
      if (inputRef.current) inputRef.current.value = ''
      onImageChange(false)
    },
  }))

  const handleFile = (file: File | undefined) => {
    if (disabled || !file) return
    if (file.size > maxBytes) {
      setFileError(`That file is ${formatBytes(file.size)}. The limit is ${formatBytes(maxBytes)}.`)
      if (inputRef.current) inputRef.current.value = ''
      return
    }
    setFileError(null)
    const reader = new FileReader()
    reader.onload = () => {
      setPreview(reader.result as string)
      onImageChange(true)
    }
    reader.readAsDataURL(file)
  }

  return (
    <div>
      <label
        className={`flex h-64 w-full max-w-160 items-center justify-center rounded-xl border-2 border-dashed border-red-200 bg-white ${
          disabled ? 'cursor-not-allowed opacity-50' : 'cursor-pointer'
        }`}
      >
        {preview ? (
          <img src={preview} alt="uploaded letter" className="h-full w-full object-contain p-4" />
        ) : (
          <span className="text-sm text-slate-400">
            {disabled ? 'Predicting…' : 'Click to upload an image of one letter'}
          </span>
        )}
        <input
          ref={inputRef}
          type="file"
          accept="image/*"
          className="hidden"
          disabled={disabled}
          onChange={(e) => handleFile(e.target.files?.[0])}
        />
      </label>
      {fileError && <p className="mt-2 text-xs text-rose-600">{fileError}</p>}
    </div>
  )
})

export default UploadImage
