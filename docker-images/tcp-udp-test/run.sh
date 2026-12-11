#!/bin/sh
nc -kvl 1234 & nc -uvl 5678
