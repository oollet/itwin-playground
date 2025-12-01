# iTwin Report Generator

A clean, professional Python tool for generating reports from the Bentley iTwin Platform.

This tool connects to the iTwin Platform REST APIs to extract iModel information and generates beautifully formatted Markdown reports with optional PDF export.

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set up your credentials (see Authentication section below)
cp env.example .env
# Edit .env with your CLIENT_ID and CLIENT_SECRET

# 3. Generate a report
python generate_report.py --itwin-id <YOUR_ITWIN_ID> --imodel-id <YOUR_IMODEL_ID>
```

---

## 📋 Prerequisites

- **Python 3.10+** (tested with 3.11)
- **Bentley Developer Account** with API access
- **An existing iTwin and iModel** (see "Getting an iTwin & iModel" below)

---

## 🔧 Installation

### 1. Clone or Download

```bash
cd itwin_report
```

### 2. Create Virtual Environment (Recommended)

```bash
python -m venv venv

# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Install PDF Dependencies (Optional)

If you want PDF export, WeasyPrint requires additional system dependencies:

**macOS:**
```bash
brew install pango
```

**Ubuntu/Debian:**
```bash
sudo apt-get install libpango-1.0-0 libpangocairo-1.0-0
```

**Windows:**
See [WeasyPrint Windows installation](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html#windows)

---

## 🔐 Authentication Setup

This tool uses **OAuth 2.0 Client Credentials** flow for authentication.

### Step 1: Register an Application

1. Go to [Bentley Developer Portal](https://developer.bentley.com/)
2. Sign in with your Bentley account
3. Navigate to **My Apps** → **Register New**
4. Configure your application:
   - **Application Type**: Service
   - **Scopes**: Select `itwin-platform`, `imodels:read`, `itwins:read`
5. Save and note your **Client ID** and **Client Secret**

### Step 2: Configure Environment

Copy the example environment file:

```bash
cp env.example .env
```

Edit `.env` with your credentials:

```env
CLIENT_ID=your_client_id_here
CLIENT_SECRET=your_client_secret_here
SCOPES=itwin-platform imodels:read itwins:read
```

> ⚠️ **Security Note**: Never commit `.env` to version control!

---

## 🏗️ Getting an iTwin & iModel

If you don't have an existing iTwin and iModel, follow these steps:

### Option 1: Use the Sample iModel Tutorial

1. Visit [iTwin Developer Getting Started](https://developer.bentley.com/tutorials/quickstart-web-and-service-apps/)
2. Follow the tutorial to create a sample iTwin and iModel
3. Note the **iTwin ID** and **iModel ID** from the tutorial

### Option 2: Create Your Own

1. Go to [iTwin Platform Portal](https://developer.bentley.com/my-itwins/)
2. Create a new iTwin (Project or Asset)
3. Upload an iModel using the [iModel Console](https://developer.bentley.com/imodel-console/)
4. Copy the iTwin ID and iModel ID from the portal

### Finding Your IDs

- **iTwin ID**: Available in the iTwin Platform Portal URL or details page
- **iModel ID**: Available in the iModel details or via the iModels API

---

## 📖 Usage

### Basic Usage

```bash
python generate_report.py --itwin-id <ITWIN_ID> --imodel-id <IMODEL_ID>
```

### With PDF Export

```bash
python generate_report.py --itwin-id <ITWIN_ID> --imodel-id <IMODEL_ID> --pdf
```

### All Options

```bash
python generate_report.py \
    --itwin-id <ITWIN_ID> \
    --imodel-id <IMODEL_ID> \
    --output-dir ./reports \
    --filename my_report \
    --pdf \
    --json
```

### CLI Options

| Option | Description | Default |
|--------|-------------|---------|
| `--itwin-id` | iTwin ID (required) | - |
| `--imodel-id` | iModel ID (required) | - |
| `--output-dir` | Output directory | Current directory |
| `--filename` | Base filename (no extension) | `report` |
| `--pdf` | Also export as PDF | No |
| `--json` | Also export raw data as JSON | No |
| `--quiet` | Suppress progress output | No |
| `--version` | Show version | - |

### Output

The tool generates:

- `report.md` - Professional Markdown report
- `report.pdf` - PDF version (if `--pdf` flag used)
- `report.json` - Raw data (if `--json` flag used)

---

## 📁 Project Structure

```
itwin_report/
├── generate_report.py   # CLI entry point
├── itwin_api.py         # iTwin Platform API client
├── report_generator.py  # Report generation logic
├── requirements.txt     # Python dependencies
├── env.example          # Example environment file
├── .gitignore           # Git ignore rules
└── README.md            # This file
```

---

## 🔌 Integration with Web Apps

The code is designed to be easily integrated into web applications:

### Python API

```python
from itwin_api import get_report_data, get_report_data_as_dict
from report_generator import generate_report

# Get report data as Python objects
report_data = get_report_data(itwin_id, imodel_id)

# Get as dictionary (for JSON serialization)
data_dict = get_report_data_as_dict(itwin_id, imodel_id)

# Generate markdown report
markdown = generate_report(report_data)
```

### FastAPI Example

```python
from fastapi import FastAPI
from generate_report import generate_report_api

app = FastAPI()

@app.get("/api/report/{itwin_id}/{imodel_id}")
async def get_report(itwin_id: str, imodel_id: str, format: str = "json"):
    return generate_report_api(itwin_id, imodel_id, format)
```

### Flask Example

```python
from flask import Flask, jsonify
from generate_report import generate_report_api

app = Flask(__name__)

@app.route("/api/report/<itwin_id>/<imodel_id>")
def get_report(itwin_id, imodel_id):
    format = request.args.get("format", "json")
    return jsonify(generate_report_api(itwin_id, imodel_id, format))
```

---

## 📊 Sample Report Output

```markdown
# iModel Analysis Report

> **Professional Infrastructure Digital Twin Report**

---

## 📋 Report Metadata

| Property | Value |
|----------|-------|
| **Report Generated** | December 01, 2025 at 14:30 UTC |
| **iTwin ID** | `abc123-def456-...` |
| **iModel ID** | `xyz789-uvw012-...` |

---

## 🏗️ iTwin Information

| Property | Value |
|----------|-------|
| **Name** | My Infrastructure Project |
| **Type** | Project |
| **Status** | Active |

...
```

---

## 🛠️ Troubleshooting

### Authentication Errors

```
❌ Authentication failed: ...
```

**Solutions:**
1. Verify `CLIENT_ID` and `CLIENT_SECRET` in `.env`
2. Ensure your app has the correct scopes enabled
3. Check that your Bentley account has access to the iTwin

### Resource Not Found

```
❌ Resource not found: /itwins/...
```

**Solutions:**
1. Verify the iTwin ID is correct
2. Ensure your app has access permissions to the iTwin
3. Check that the iTwin exists and is not deleted

### PDF Export Fails

```
❌ PDF export failed: No module named 'weasyprint'
```

**Solutions:**
1. Install WeasyPrint: `pip install weasyprint`
2. Install system dependencies (see Installation section)

---

## 📚 API Reference

### iTwin Platform Documentation

- [Developer Portal](https://developer.bentley.com/)
- [API Overview](https://developer.bentley.com/apis/)
- [iModels API](https://developer.bentley.com/apis/imodels/)
- [iTwins API](https://developer.bentley.com/apis/itwins/)
- [Authorization Guide](https://developer.bentley.com/apis/overview/authorization/)

### Useful Links

- [Getting Started Tutorial](https://developer.bentley.com/tutorials/)
- [Sample iModel Setup](https://developer.bentley.com/tutorials/quickstart-web-and-service-apps/)
- [iModel Console](https://developer.bentley.com/imodel-console/)

---

## 🚧 Future Enhancements

- [ ] Integration with iTwin Insights API for detailed element counts
- [ ] Support for iModel.js for advanced querying
- [ ] Real-time report generation with WebSocket updates
- [ ] Chart/graph generation for visual reports
- [ ] Multi-iModel comparison reports

---

## 📄 License

MIT License - feel free to use and modify for your projects.

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

---

*Built with ❤️ for the iTwin Platform community*

