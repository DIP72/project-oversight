import { useState } from 'react';
import { uploadFile } from '../api/incidents';

export default function useUpload() {
  const [uploadState, setUploadState] = useState({
    loading: false,
    result: null,
    error: null,
  });

  const handleUpload = async (file) => {
    setUploadState({ loading: true, result: null, error: null });

    try {
      const result = await uploadFile(file);
      setUploadState({ loading: false, result, error: null });
    } catch (error) {
      setUploadState({ loading: false, result: null, error: error.message });
    }
  };

  const resetUpload = () => {
    setUploadState({ loading: false, result: null, error: null });
  };

  return { uploadState, handleUpload, resetUpload };
}
