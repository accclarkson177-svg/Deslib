# Agent Instructions: Desktop Library (桌面图书馆)

## 1. Project Overview
"Desktop Library" is an open-source, interactive desktop widget built with Python and PyQt6. It acts as an aesthetically pleasing, empty shell on the user's desktop. Users can drag and drop their own PDF files into it. The app will extract the cover, display it dynamically on the desktop, and encourage the user to read through visual cues and smooth interactions.

## 2. Core Tech Stack
- **GUI Framework:** PyQt6 (Frameless window, custom paint events, drag-and-drop).
- **PDF Processing:** PyMuPDF (`fitz`) for extracting the first page (as cover) and Table of Contents (TOC).
- **Data Storage:** SQLite or JSON for mapping local files to their cached covers and metadata.

## 3. Key Features & Implementation Logic

### 3.1. The "Empty Shell" Initialization
- On first launch, check for a local user directory (e.g., `~/.desktop_library/`).
- If it doesn't exist, create it along with subfolders for `covers/` and `books/`.
- Display a visually distinct "Drop Zone" UI (e.g., a dashed outline) indicating the shelf is empty. Do NOT bundle any PDFs.

### 3.2. Frameless Widget & Drag-and-Drop
- Set window flags to `Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnBottomHint` (or standard widget behavior depending on OS).
- Enable transparent background: `setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)`.
- Reimplement `dragEnterEvent` and `dropEvent` to accept `.pdf` files.
- **Action:** When a PDF is dropped, copy the file to the local `books/` directory and trigger the extraction pipeline.

### 3.3. Metadata Pipeline (PyMuPDF)
Create a worker thread (to prevent UI blocking) that uses `fitz`:
- **Cover Extraction:** Open the PDF, render page 0 as a Pixmap, convert to a standard image format (PNG), and save it to the `covers/` directory.
- **TOC Extraction:** Use `doc.get_toc()` to fetch chapter titles. Store this metadata in the local JSON/DB.

### 3.4. UI & Interaction Design
- **Book Item:** Represent each book using the extracted cover image. Add a subtle shadow effect.
- **Hover State:** When the user hovers over a book, display a floating tooltip or custom popup showing the Book Title and the first 3-5 lines of the TOC.
- **Click Action:** Double-clicking the book should open the PDF using the system's default PDF viewer (`os.startfile` on Windows, `subprocess.call` on macOS/Linux).

## 4. Coding Rules for the AI Agent
1. **Modularity:** Separate the UI logic (Main Window, Book Widget) from the backend logic (File Manager, PDF Parser).
2. **Asynchronous Operations:** All file copying and PDF cover rendering MUST be done on a `QThread` to keep the UI perfectly smooth.
3. **Modern Styling:** Use PyQt6's StyleSheet (QSS) extensively to make the UI look modern (rounded corners, soft shadows).
4. **Step-by-Step Generation:** 
   - First, write the basic Frameless Window with Drag-and-Drop capability.
   - Second, implement the PyMuPDF cover extraction.
   - Third, implement the visual bookshelf layout.

**Goal:** Provide the initial project scaffold and `main.py` entry point strictly following these constraints.