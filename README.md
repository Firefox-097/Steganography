# Image Steganography

A web-based image steganography application that allows users to hide and retrieve secret messages from images.Started as a college project and later expanded into a real-world application.

## What is Steganography?

Steganography is the practice of concealing information inside another file, such as hiding text within a file, message, image, or video.

## Features

- Encode secret messages into images
- Decode hidden messages from images
- Simple and user-friendly interface
- Browser-based application
- Experimental model for a specific sequential red-channel LSB method

The detector is experimental, not a forensic tool. Short messages are often
missed and ordinary images can be flagged. It is not a general detector for
all steganography methods. See [training results](training/README.md).

## How to Use

1. Upload a suspicious image.
2. Enter any secret message in text format needed to be encoded inside image.
3. Click Encode.
4. Save the new generated image.
5. Use Decode section to retrieve hidden messages(if any).


## Repository Contents

- Steganography.ipynb
- Source code files
- Project assets

## Author

Firefox-097

## Reference

* https://www.geeksforgeeks.org/image-based-steganography-using-python/

## Notes

* This project is based on image steganography techniques for hiding and retrieving secret messages.
* PNG images are recommended for best compatibility and reliability.
* This project is intended for educational and learning purposes.
Feel free to explore, learn, and contribute.
