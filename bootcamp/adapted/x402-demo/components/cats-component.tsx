'use client'

import { useState, useEffect } from 'react'

interface CatsComponentProps {
  contentType: 'cheap' | 'expensive'
}

const CAT_QUERIES = {
  cheap: ['angry+cat', 'starving+cat', 'sad+cat'],
  expensive: ['happy+cat', 'rich+cat', 'luxury+cat'],
}

export function CatsComponent({ contentType }: CatsComponentProps) {
  const [gifs, setGifs] = useState<string[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const queries = CAT_QUERIES[contentType]
    const promises = queries.map((q) =>
      fetch(
        `https://api.giphy.com/v1/gifs/search?api_key=GlVGYHkrB1w44qF7QxcsgGcY9SFBh7O5&q=${q}&limit=1&rating=g`
      )
        .then((r) => r.json())
        .then((d) => d.data[0]?.images?.fixed_height?.url || '')
    )
    Promise.all(promises).then((urls) => {
      setGifs(urls.filter(Boolean))
      setLoading(false)
    })
  }, [contentType])

  if (loading) {
    return (
      <div className="flex justify-center items-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-purple-700" />
      </div>
    )
  }

  return (
    <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
      {gifs.map((url, i) => (
        <img
          key={i}
          src={url}
          alt={`${contentType} cat ${i + 1}`}
          className="rounded-lg w-full"
        />
      ))}
    </div>
  )
}