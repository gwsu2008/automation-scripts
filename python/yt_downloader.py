import yt_dlp
import argparse
import time

def download_video(url, file_type, cookie_options=None):
    ydl_opts = {'outtmpl': '%(title)s.%(ext)s'}
    if file_type == 'm4a':
        print("Downloading audio in m4a format...")
        ydl_opts.update({
            'format': 'bestaudio[ext!=m4a]',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'm4a',
                'preferredquality': '256',
            }],
            'postprocessor_args': {
                'extractaudio': ['-c:a', 'aac', '-b:a', '256k'],
            },
        })
    elif file_type == 'mp3':
        print("Downloading audio in mp3 format...")
        ydl_opts.update({
            'format': 'bestaudio/best',
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '256',
            }],
        })
    elif file_type == 'fhd':
        print("Downloading video in FHD format...")
        ydl_opts.update({
            'format': 'bestvideo[ext=mp4][vcodec^=avc1]+bestaudio[ext=m4a][acodec^=mp4a]/best[ext=mp4]',
            'format_sort': ['res:1080', 'vcodec:h264'],
            'merge_output_format': 'mp4',
        })
    elif file_type == 'fhd-h265':
        print("Downloading and encoding video in FHD H.265 format...")
        ydl_opts.update({
            'format': (
                'bestvideo[height<=1080]+bestaudio[ext=m4a][acodec^=mp4a]'
            ),
            'format_sort': ['res:1080'],
            'merge_output_format': 'mp4',
            'postprocessor_args': {
                'Merger': [
                    '-c:v', 'hevc_nvenc',
                    '-preset', 'p6',
                    '-rc', 'vbr',
                    '-cq', '28',
                    '-b:v', '0',
                    '-maxrate', '3500k',
                    '-bufsize', '7000k',
                    '-tag:v', 'hvc1',
                    '-c:a', 'copy',
                ],
            },
        })
    elif file_type == 'uhd':
        print("Downloading video in UHD format...")
        ydl_opts.update({
            'format': (
                'bestvideo[height<=3840][ext=mp4]+'
                'bestaudio[ext=m4a][acodec^=mp4a]/'
                'bestvideo[height<=3840]+bestaudio[acodec^=mp4a]/'
                'bestvideo[height<=3840]+bestaudio/best'
            ),
            'merge_output_format': 'mp4',
            'postprocessor_args': {
                'Merger': [
                    '-map', '0:v',
                    '-map', '0:a',
                    '-c:v', 'copy',
                    '-c:a', 'aac',
                    '-profile:a', 'aac_low',
                    '-b:a', '256k',
                ],
            },
        })
    else:
        ydl_opts.update({
            'format': 'bestvideo*+bestaudio/best',
            'merge_output_format': 'mp4',
        })

    max_retries = 3
    http_403_retries = 0
    auth_retry_attempted = False
    while True:
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            return
        except yt_dlp.utils.DownloadError as error:
            error_message = str(error).casefold()
            is_bot_check = (
                'sign in to confirm' in error_message
                and 'not a bot' in error_message
            )
            if is_bot_check:
                if auth_retry_attempted:
                    print(
                        "The sign-in retry was rejected. Check that the selected "
                        "YouTube account is signed in and its cookies are current."
                    )
                    raise
                if not cookie_options:
                    print(
                        "YouTube requires sign-in for this video. Retry with "
                        "--cookies-from-browser chrome (or another supported browser), "
                        "or provide a Netscape cookie file with --cookies PATH."
                    )
                    raise
                ydl_opts.update(cookie_options)
                auth_retry_attempted = True
                print("YouTube requested sign-in. Retrying once with the supplied cookies...")
                continue

            if 'HTTP Error 403' not in str(error) or http_403_retries >= max_retries:
                raise
            http_403_retries += 1
            print("Download failed with HTTP 403. Retrying in 5 seconds...")
            time.sleep(5)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Download a video using yt-dlp.')
    parser.add_argument('video_url', help='Video URL to download')
    parser.add_argument(
        '--file-type',
        choices=['m4a', 'mp3', 'fhd', 'fhd-h265', 'uhd'],
        default='uhd',
        help='Output file type (default: uhd)',
    )
    cookie_group = parser.add_mutually_exclusive_group()
    cookie_group.add_argument(
        '--cookies-from-browser',
        metavar='BROWSER',
        help='Use the default profile from this browser if YouTube requires sign-in',
    )
    cookie_group.add_argument(
        '--cookies',
        metavar='PATH',
        help='Use this Netscape-format cookie file if YouTube requires sign-in',
    )
    args = parser.parse_args()
    cookie_options = None
    if args.cookies_from_browser:
        cookie_options = {
            'cookiesfrombrowser': (args.cookies_from_browser, None, None, None),
        }
    elif args.cookies:
        cookie_options = {'cookiefile': args.cookies}
    download_video(args.video_url, args.file_type, cookie_options)
