# Pterodactyl Addons Documentation Generator

**Pterodactyl-addons-doc-generator** is an open-source Python tool designed to **automatically generate HTML installation guides** for Pterodactyl addons by comparing the differences between two Git branches.

It is free to use, modify, and distribute under the MIT license.  
Its goal is to save time for developers and hosting providers by automating the creation of step-by-step installation instructions.

---

## 🚀 Features
- **Automatic Git diff parsing** between a base branch and a feature branch.
- Generates a **fully structured HTML guide** with:
  - Step-by-step instructions.
  - Syntax-highlighted code blocks ready to copy.
  - File-specific recommendations (e.g., "Replace the entire file" for heavily modified files).
  - Automatic handling of special placement cases (e.g., `routes/api-client.php` always marked as “After”).
  - Smart detection of "insert before final brace" placements.
- Generates an **index page** linking to all generated guides.
- Produces clean, modern, and readable output.

---

## 📋 Requirements
- **Python 3.9+**
- **Git** installed and accessible from the command line.
- **[Rich](https://github.com/Textualize/rich)** (for colorful console output).

Install Rich with:
```bash
pip install rich
```

---

## ⚙️ Installation
```bash
# Clone the repository
git clone https://github.com/<your-username>/Pterodactyl-addons-doc-generator.git
cd Pterodactyl-addons-doc-generator
```

Since there is no `requirements.txt`, simply install the `rich` module as shown above.

---

## 💡 Usage
```bash
python generate_guide.py [base_branch] [feature_branch] [--repo /path/to/pterodactyl]
```

- **`base_branch`** → The base branch to compare from (e.g., `master` or `develop`).
- **`feature_branch`** → The branch containing your addon modifications.
- **`--repo`** *(optional)* → Path to the Pterodactyl repository. Defaults to the current directory.

If you run the script without parameters, it will automatically detect the repository and may prompt you to choose branches interactively.

---

## 📦 Output
- Generates an **HTML installation guide** in a branch-specific folder.
- Creates/updates an **`index.html`** file that lists all available addon guides.

Example output:
```
/output/
  ├── index.html
  ├── my-addon-branch/
  │    └── guide.html
```

---

## 🛠 Example
```bash
python generate_guide.py master my-addon --repo ~/Projects/Pterodactyl
```
This will:
1. Compare `master` with `my-addon`.
2. Parse all modified files.
3. Generate a modern HTML guide with numbered steps.

---

## 📜 License
This project is licensed under the **MIT License**.  
You are free to **use, modify, and redistribute** it for both personal and commercial purposes, as long as the license notice is preserved.

---

## ❤️ Contributing
Contributions are welcome!  
Feel free to open issues, suggest improvements, or submit pull requests to enhance the tool.
