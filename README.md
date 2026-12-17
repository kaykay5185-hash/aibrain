# Ai Brain Office site

This is a static website that can be published for free with GitHub Pages. Its free address will be `https://YOUR-USERNAME.github.io/YOUR-REPOSITORY/`.

## Publish it

1. Create a GitHub account if you do not already have one, then create a **public** repository.
2. Upload the website files and folders from this project to the repository's top level. Include `.github/workflows/pages.yml`; do not upload `.env`.
3. Name the repository `YOUR-USERNAME.github.io` for the shorter address, or keep its name for the address shown above.
4. In the repository, open **Settings > Pages** and set the build source to **GitHub Actions**.
5. Open the **Actions** tab and wait for **Deploy static site to GitHub Pages** to finish. GitHub will show the published address under **Settings > Pages**.

The workflow also deploys future changes pushed to the `main` branch.

## What works on Pages

The HTML, CSS, images, navigation, and report form work as a static site. The video link opens the channel on YouTube. The report form prepares an email in the visitor's email app; it cannot send mail in the background.

GitHub Pages does not run `server.py`, so the Python API endpoints and server-side email delivery are unavailable there. Keep `.env` and all API or email credentials private. For a custom domain, register a domain and configure its DNS with the domain provider; GitHub Pages supplies the hosting, not a free custom domain name.
