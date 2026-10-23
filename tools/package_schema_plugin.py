import os
import zipfile
import shutil

def main():
    src_dir = 'wp-plugin/ipob-schema'
    dist_dir = 'wp-plugin/dist'
    os.makedirs(dist_dir, exist_ok=True)
    zip_path = os.path.join(dist_dir, 'ipob-schema-1.0.0.zip')

    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(src_dir):
            for file in files:
                full_path = os.path.join(root, file)
                rel_path = os.path.relpath(full_path, 'wp-plugin')
                z.write(full_path, rel_path)

    size = os.path.getsize(zip_path)
    print(f"Created {zip_path} ({size} bytes)")

    # Copy to review directory
    review_dir = 'h-a-exchange/antigravity-notes/for-review'
    os.makedirs(review_dir, exist_ok=True)
    review_zip = os.path.join(review_dir, 'ipob-schema-1.0.0.zip')
    shutil.copy2(zip_path, review_zip)
    print(f"Copied to {review_zip}")

    # Copy to Desktop IPOB_UPLOADS_READY
    desktop_dir = r"C:\Users\Raj K Verma\Desktop\IPOB_UPLOADS_READY"
    if os.path.exists(desktop_dir):
        desktop_zip = os.path.join(desktop_dir, 'ipob-schema-1.0.0.zip')
        shutil.copy2(zip_path, desktop_zip)
        print(f"Copied to {desktop_zip}")

if __name__ == '__main__':
    main()
