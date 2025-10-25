import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useDropzone } from 'react-dropzone'
import axios from 'axios'
import toast from 'react-hot-toast'

const UploadForm = () => {
  const navigate = useNavigate()
  const [loading, setLoading] = useState(false)
  const [formData, setFormData] = useState({
    language: '',
    character: '',
    description: '',
    target_platforms: 'youtube'
  })
  const [files, setFiles] = useState({
    audio: null,
    video: null,
    thumbnail: null
  })

  const onDrop = (acceptedFiles, fileType) => {
    if (acceptedFiles.length > 0) {
      setFiles(prev => ({
        ...prev,
        [fileType]: acceptedFiles[0]
      }))
    }
  }

  const audioDropzone = useDropzone({
    onDrop: (files) => onDrop(files, 'audio'),
    accept: {
      'audio/*': ['.mp3', '.wav', '.m4a']
    },
    multiple: false
  })

  const videoDropzone = useDropzone({
    onDrop: (files) => onDrop(files, 'video'),
    accept: {
      'video/*': ['.mp4', '.avi', '.mov', '.mkv']
    },
    multiple: false
  })

  const thumbnailDropzone = useDropzone({
    onDrop: (files) => onDrop(files, 'thumbnail'),
    accept: {
      'image/*': ['.jpg', '.jpeg', '.png']
    },
    multiple: false
  })

  const handleSubmit = async (e) => {
    e.preventDefault()
    
    if (!files.audio || !files.video) {
      toast.error('Please upload both audio and video files')
      return
    }

    if (!formData.language || !formData.character) {
      toast.error('Please fill in all required fields')
      return
    }

    setLoading(true)

    try {
      const submitData = new FormData()
      
      // Add files
      submitData.append('audio_file', files.audio)
      submitData.append('video_file', files.video)
      if (files.thumbnail) {
        submitData.append('thumbnail_file', files.thumbnail)
      }
      
      // Add form data
      submitData.append('language', formData.language)
      submitData.append('character', formData.character)
      submitData.append('description', formData.description)
      submitData.append('target_platforms', formData.target_platforms)

      const response = await axios.post('/uploads/submit', submitData, {
        headers: {
          'Content-Type': 'multipart/form-data'
        }
      })

      toast.success('Files uploaded successfully! Processing started.')
      navigate('/')
    } catch (error) {
      console.error('Upload failed:', error)
      toast.error(error.response?.data?.detail || 'Upload failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const removeFile = (fileType) => {
    setFiles(prev => ({
      ...prev,
      [fileType]: null
    }))
  }

  return (
    <div className="min-h-screen bg-gray-50 py-12">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="bg-white shadow rounded-lg">
          <div className="px-6 py-4 border-b border-gray-200">
            <h1 className="text-2xl font-bold text-gray-900">Upload Video</h1>
            <p className="text-gray-600">Upload your audio, video, and thumbnail files for processing</p>
          </div>

          <form onSubmit={handleSubmit} className="p-6 space-y-8">
            {/* Audio Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Audio File *
              </label>
              <div
                {...audioDropzone.getRootProps()}
                className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors ${
                  audioDropzone.isDragActive
                    ? 'border-primary-500 bg-primary-50'
                    : files.audio
                    ? 'border-green-500 bg-green-50'
                    : 'border-gray-300 hover:border-gray-400'
                }`}
              >
                <input {...audioDropzone.getInputProps()} />
                {files.audio ? (
                  <div className="text-green-600">
                    <p className="font-medium">{files.audio.name}</p>
                    <button
                      type="button"
                      onClick={() => removeFile('audio')}
                      className="text-sm text-red-600 hover:text-red-700 mt-1"
                    >
                      Remove
                    </button>
                  </div>
                ) : (
                  <div>
                    <p className="text-gray-600">Drop audio file here or click to browse</p>
                    <p className="text-sm text-gray-500 mt-1">MP3, WAV, M4A</p>
                  </div>
                )}
              </div>
            </div>

            {/* Video Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Base Video File *
              </label>
              <div
                {...videoDropzone.getRootProps()}
                className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors ${
                  videoDropzone.isDragActive
                    ? 'border-primary-500 bg-primary-50'
                    : files.video
                    ? 'border-green-500 bg-green-50'
                    : 'border-gray-300 hover:border-gray-400'
                }`}
              >
                <input {...videoDropzone.getInputProps()} />
                {files.video ? (
                  <div className="text-green-600">
                    <p className="font-medium">{files.video.name}</p>
                    <button
                      type="button"
                      onClick={() => removeFile('video')}
                      className="text-sm text-red-600 hover:text-red-700 mt-1"
                    >
                      Remove
                    </button>
                  </div>
                ) : (
                  <div>
                    <p className="text-gray-600">Drop video file here or click to browse</p>
                    <p className="text-sm text-gray-500 mt-1">MP4, AVI, MOV, MKV</p>
                  </div>
                )}
              </div>
            </div>

            {/* Thumbnail Upload */}
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                Thumbnail Image (Optional)
              </label>
              <div
                {...thumbnailDropzone.getRootProps()}
                className={`border-2 border-dashed rounded-lg p-6 text-center cursor-pointer transition-colors ${
                  thumbnailDropzone.isDragActive
                    ? 'border-primary-500 bg-primary-50'
                    : files.thumbnail
                    ? 'border-green-500 bg-green-50'
                    : 'border-gray-300 hover:border-gray-400'
                }`}
              >
                <input {...thumbnailDropzone.getInputProps()} />
                {files.thumbnail ? (
                  <div className="text-green-600">
                    <p className="font-medium">{files.thumbnail.name}</p>
                    <button
                      type="button"
                      onClick={() => removeFile('thumbnail')}
                      className="text-sm text-red-600 hover:text-red-700 mt-1"
                    >
                      Remove
                    </button>
                  </div>
                ) : (
                  <div>
                    <p className="text-gray-600">Drop thumbnail image here or click to browse</p>
                    <p className="text-sm text-gray-500 mt-1">JPG, PNG</p>
                  </div>
                )}
              </div>
            </div>

            {/* Form Fields */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label htmlFor="language" className="block text-sm font-medium text-gray-700 mb-2">
                  Language *
                </label>
                <input
                  type="text"
                  id="language"
                  required
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                  placeholder="e.g., English, Spanish, French"
                  value={formData.language}
                  onChange={(e) => setFormData(prev => ({ ...prev, language: e.target.value }))}
                />
              </div>

              <div>
                <label htmlFor="character" className="block text-sm font-medium text-gray-700 mb-2">
                  Character *
                </label>
                <input
                  type="text"
                  id="character"
                  required
                  className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                  placeholder="e.g., Mickey Mouse, Elsa, Spider-Man"
                  value={formData.character}
                  onChange={(e) => setFormData(prev => ({ ...prev, character: e.target.value }))}
                />
              </div>
            </div>

            <div>
              <label htmlFor="description" className="block text-sm font-medium text-gray-700 mb-2">
                Video Description
              </label>
              <textarea
                id="description"
                rows={3}
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                placeholder="Describe the video content..."
                value={formData.description}
                onChange={(e) => setFormData(prev => ({ ...prev, description: e.target.value }))}
              />
            </div>

            <div>
              <label htmlFor="target_platforms" className="block text-sm font-medium text-gray-700 mb-2">
                Target Platforms
              </label>
              <select
                id="target_platforms"
                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-primary-500 focus:border-primary-500"
                value={formData.target_platforms}
                onChange={(e) => setFormData(prev => ({ ...prev, target_platforms: e.target.value }))}
              >
                <option value="youtube">YouTube</option>
                <option value="youtube,tiktok">YouTube + TikTok</option>
                <option value="youtube,instagram">YouTube + Instagram</option>
                <option value="youtube,facebook">YouTube + Facebook</option>
                <option value="youtube,tiktok,instagram,facebook">All Platforms</option>
              </select>
            </div>

            {/* Submit Button */}
            <div className="flex justify-end space-x-4">
              <button
                type="button"
                onClick={() => navigate('/')}
                className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50 transition-colors"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={loading}
                className="px-6 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 focus:outline-none focus:ring-2 focus:ring-primary-500 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
              >
                {loading ? 'Uploading...' : 'Upload & Process'}
              </button>
            </div>
          </form>
        </div>
      </div>
    </div>
  )
}

export default UploadForm
