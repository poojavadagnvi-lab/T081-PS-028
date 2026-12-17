# T081-PS-028 – Chit Fund Management System

## 1. Project Overview

The Chit Fund Management System is a command-file-driven application designed to manage the monthly activities of a chit fund group.

The system aims to automate member payment tracking, late payment penalties, auction processing, prize distribution, dividend calculations, defaulter management, and final settlement.

## 2. Project Objectives

- Maintain chit group and member information.
- Track monthly payments and outstanding balances.
- Calculate late payment penalties according to business rules.
- Identify eligible bidders.
- Process auctions and select winners.
- Calculate prize money, foreman commission, and member dividends.
- Track payment defaults and member substitutions.
- Generate monthly statements and final reports.

## 3. Technologies Used

- Python 3
- CSV files
- Git
- GitHub
- Visual Studio Code

## 4. Project Structure

```text
T081-PS-028/
├── chit_engine.py
├── test_chit_engine.py
├── groups.csv
├── members.csv
├── commands.csv
├── README.md
├── READ.md
├── DESIGN.md
├── Chit_Fund_Use_Case_Diagram.pdf
└── docs/
    ├── DESIGN_DOCUMENT.pdf
    └── DECISION_LOG.md
```

## 5. File Description

- `chit_engine.py`: Python implementation of the current system.
- `test_chit_engine.py`: Unit tests for implemented functionality.
- `groups.csv`: Stores chit group configuration.
- `members.csv`: Stores member information.
- `commands.csv`: Contains sample monthly commands.
- `DESIGN.md`: Describes system design, modules, workflow, and business rules.
- `docs/DESIGN_DOCUMENT.pdf`: PDF version of the design document.
- `docs/DECISION_LOG.md`: Records key design decisions and reasons.

## 6. Prerequisites

- Python 3 installed.
- Visual Studio Code or another Python-compatible editor.
- Git (required only for cloning and version control).

No external Python packages are required for the current implementation because it uses Python's built-in modules.

## 7. Installation Instructions

Clone the repository:

```bash
git clone https://github.com/poojavadagnvi-lab/T081-PS-028.git
```

Open the project directory:

```bash
cd T081-PS-028
```

Alternatively, download the repository ZIP from GitHub and extract it.

## 8. How to Run the Application

Open the project folder in Visual Studio Code.

Open Terminal → New Terminal.

Run:

```bash
py chit_engine.py
```

Alternatively:

```bash
python chit_engine.py
```

On systems using Python 3:

```bash
python3 chit_engine.py
```

The application loads group and member information, records the payment demonstrated by the current implementation, and displays a summary report.

## 9. Input Data

### groups.csv

Contains group ID, total chit value, duration in months, and random seed.

### members.csv

Contains each member's unique ID, name, and associated group ID.

### commands.csv

Contains sample monthly actions intended for command-processing functionality.

## 10. Testing Instructions

The project uses Python's built-in unittest framework.

Run the test suite:

```bash
py -m unittest -v
```

Alternatively:

```bash
python -m unittest -v
```

The tests cover the currently implemented functionality, including:

- Member creation.
- Payment recording.
- Invalid payment handling.
- Group loading.
- Member loading.

## 11. Current Implementation Status

The current initial implementation establishes basic data structures for members and chit groups. It loads group and member information from CSV files, validates basic input data, records a payment, and displays a summary report.

Payment collection, late penalties, auction processing, dividend distribution, default management, command-file execution, and final settlement require further implementation and testing.

## 12. Expected Outcome

The completed system is intended to provide a structured way to manage chit fund operations, maintain member records, apply business rules consistently, and generate monthly and final financial reports.

## 13. Future Enhancements

- Complete command-file processing.
- Automated payment and penalty calculations.
- Auction and dividend processing.
- Defaulter and guarantor management.
- Monthly and final settlement reports.
- Automated testing of all official business rules.

## 14. Project Team

Team ID:T081

Problem Statement: PS-028

Project Title:Chit Fund Auction Engine with Dividend Distribution and Defaulter Handling

Repository: https://github.com/poojavadagnvi-lab/T081-PS-028
## Demo Video

Project demonstration (approximately 5 minutes):

[Watch the Chit Fund Management System Demo](https://drive.google.com/file/d/1NL_1JCJp1wBBE4hm3OeNW69FzBkMw3JR/view?usp=drivesdk)

