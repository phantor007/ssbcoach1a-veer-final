#!/bin/bash
# SSB Coach 1A - Create Express Views Directory Structure
# This script creates all required directories for Express.js to find templates

echo "Creating Express.js views directory structure..."

# Create main views directory
mkdir -p views

# Create pages subdirectories
mkdir -p views/pages
mkdir -p views/pages/auth

# Create dashboard subdirectories  
mkdir -p views/dashboard

# Create component subdirectories
mkdir -p views/components
mkdir -p views/partials

# Create error pages directory
mkdir -p views/errors

# Create specific page directories
mkdir -p views/tests
mkdir -p views/coaches
mkdir -p views/centers
mkdir -p views/blog

# Create layout directory
mkdir -p views/layouts

# Create includes directory for reusable components
mkdir -p views/includes

echo "Directory structure created:"
echo "views/"
echo "├── components/"
echo "├── dashboard/"
echo "├── errors/" 
echo "├── includes/"
echo "├── layouts/"
echo "├── pages/"
echo "│   └── auth/"
echo "├── partials/"
echo "├── tests/"
echo "├── coaches/"
echo "├── centers/"
echo "└── blog/"

# Create placeholder files to ensure directories exist in Git
touch views/components/.gitkeep
touch views/dashboard/.gitkeep
touch views/errors/.gitkeep
touch views/includes/.gitkeep
touch views/layouts/.gitkeep
touch views/pages/.gitkeep
touch views/pages/auth/.gitkeep
touch views/partials/.gitkeep
touch views/tests/.gitkeep
touch views/coaches/.gitkeep
touch views/centers/.gitkeep
touch views/blog/.gitkeep

echo "✅ Express views directory structure created successfully!"
echo "📁 All directories are ready for EJS templates"