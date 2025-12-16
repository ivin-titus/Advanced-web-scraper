import os

from colorama import Fore
import pyfiglet
from tabulate import tabulate

from scraper_utils import (
    scrape_archive_docs,
    scrape_by_class,
    scrape_by_element,
    scrape_by_id,
    scrape_links,
)


def _print_table_results(tables: list[dict]) -> None:
    for table in tables:
        data = table.get("data") or {}
        header = data.get("header") or []
        rows = data.get("data") or []
        print(tabulate(rows, headers=header, tablefmt="grid"))
        print("\n")


def _print_text_results(items: list[dict]) -> None:
    for item in items:
        print(item.get("data", ""))


if __name__ == "__main__":
    styled_text = pyfiglet.figlet_format("WEB SCRAPER", font="doom")
    print(Fore.BLUE + styled_text)
    print(
        Fore.LIGHTBLUE_EX
        + "https://github.com/abin-karukappallil/Advanced-web-scraper\n"
        + Fore.WHITE
    )

    url = input("Enter the URL: ")
    choice = input(
        Fore.BLUE
        + "\n1. Scrape with class name.\n2. Scrape with element.\n3. Scarpe with id.\n4. Scrape hidden links\n5. Scrape confidential documents\nChoose an option: "
        + Fore.WHITE
    )

    if choice == "1":
        _class = input("Enter the class you want to scrape: ")
        result = scrape_by_class(url, _class, split_items=False, timeout=600)

        if isinstance(result, str):
            print(Fore.RED + "Error in fetching the data", result)
        elif not result:
            print("No such class found")
        else:
            _print_text_results(result)

    elif choice == "2":
        element = input("Enter the element you want to scrape: ")
        result = scrape_by_element(url, element, timeout=400)

        if isinstance(result, str):
            print(Fore.RED + "Error in scraping the data")
        elif element == "table":
            _print_table_results(result)
        else:
            if result and result[0].get("data") == "No such element found":
                print("No such element found")
            else:
                _print_text_results(result)

    elif choice == "3":
        _id = input("Enter the element you want to scrape: ")
        result = scrape_by_id(url, _id, split_items=False, timeout=600)

        if isinstance(result, str):
            if result == "No elements found with the specified class.":
                print("No such id found")
            else:
                print(Fore.RED + "Error in fetching the data", result)
        else:
            for item in result:
                formatted = str(item.get("data", "")).replace("|", "\n")
                print(Fore.WHITE + formatted)

    elif choice == "4":
        result = scrape_links(url, timeout=600)

        if isinstance(result, str):
            print(Fore.RED + "Error in fetching the data", result)
        else:
            for link in result:
                print(Fore.YELLOW + link)

    elif choice == "5":
        _dir = os.getcwd()
        file_path = f"{_dir}/Results/links.txt"
        result = scrape_archive_docs(
            url,
            timeout=60,
            output_file=file_path,
            write_placeholder_if_empty=False,
        )

        if isinstance(result, list):
            if not result:
                print(Fore.RED + "No data found")
            else:
                for link in result:
                    print(Fore.YELLOW + link)
                print(Fore.WHITE + "The links are saved in Results/links.txt" + Fore.WHITE)
        else:
            print(result)
