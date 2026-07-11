import * as FileSystem from 'expo-file-system/legacy';
import * as Sharing from 'expo-sharing';
import { Platform } from 'react-native';

import { documentService } from '@/src/api/services';

function bytesToBase64(bytes: Uint8Array): string {
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/';
  let output = '';
  for (let index = 0; index < bytes.length; index += 3) {
    const first = bytes[index] ?? 0;
    const second = bytes[index + 1] ?? 0;
    const third = bytes[index + 2] ?? 0;
    const combined = (first << 16) | (second << 8) | third;
    output += chars[(combined >> 18) & 63];
    output += chars[(combined >> 12) & 63];
    output += index + 1 < bytes.length ? chars[(combined >> 6) & 63] : '=';
    output += index + 2 < bytes.length ? chars[combined & 63] : '=';
  }
  return output;
}

export async function openPdfResponse(response: Response, fileName: string, cacheKey: string): Promise<void> {
  if (Platform.OS === 'web') {
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = window.document.createElement('a');
    anchor.href = url;
    anchor.download = fileName;
    anchor.target = '_blank';
    anchor.rel = 'noopener noreferrer';
    window.document.body.appendChild(anchor);
    anchor.click();
    anchor.remove();
    window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
    return;
  }

  if (!FileSystem.cacheDirectory) throw new Error('No secure cache directory is available.');
  const safeName = fileName.replace(/[^a-zA-Z0-9._-]/g, '-');
  const uri = `${FileSystem.cacheDirectory}${cacheKey}-${safeName}`;
  const bytes = new Uint8Array(await response.arrayBuffer());
  await FileSystem.writeAsStringAsync(uri, bytesToBase64(bytes), {
    encoding: FileSystem.EncodingType.Base64,
  });
  if (!(await Sharing.isAvailableAsync())) throw new Error('Sharing is not available on this device.');
  await Sharing.shareAsync(uri, { mimeType: 'application/pdf', dialogTitle: fileName, UTI: 'com.adobe.pdf' });
}

export async function openCustomerDocument(id: string, fileName: string): Promise<void> {
  const response = await documentService.file(id);
  await openPdfResponse(response, fileName, `document-${id}`);
}
