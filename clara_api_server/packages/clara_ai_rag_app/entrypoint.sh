#!/bin/bash
set -e

# Ensure /mnt/ephemeral exists (ACA provides it by default)
if [ -d /mnt/ephemeral ]; then
    echo "Mounting /mnt/ephemeral to /dev/shm..."
    
    # Remove existing /dev/shm if necessary
    rm -rf /dev/shm
    
    # Create a symlink to ephemeral storage
    ln -s /mnt/ephemeral /dev/shm
else
    echo "Warning: /mnt/ephemeral not found. Using default /dev/shm."
fi

# Execute the original CMD
exec "$@"
