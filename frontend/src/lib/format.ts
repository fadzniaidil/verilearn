export function formatBytes(bytes: number | null): string {
  if (bytes === null) return 'Unknown size'
  if (bytes < 1024) return `${bytes} B`
  return `${(bytes / 1024).toFixed(1)} KB`
}

export function formatPermission(permission: string): string {
  return permission.replaceAll(':', ' ').replaceAll('_', ' ')
}
