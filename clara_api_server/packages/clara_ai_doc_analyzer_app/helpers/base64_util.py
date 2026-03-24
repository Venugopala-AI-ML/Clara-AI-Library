import base64
from sys import argv


def generate_base_64_utf_8(file_path: str, output_path: str = "./output.txt"):
    normal_text = None
    with open(file_path, "r") as file:
        normal_text = file.read().encode("utf-8")
    with open(output_path, "w") as file:
        file.write(base64.b64encode(normal_text).decode("utf-8"))

if __name__ == "__main__":
    args = []
    if len(argv) <= 1:
        print("Please provide path of text file to encode.")
    args.append(argv[1])
    if "--output" in argv:
        args.append(argv[argv.index("--ouput") + 1])
    generate_base_64_utf_8(*args)