#!/bin/bash

branch=`git rev-parse --abbrev-ref HEAD`
if [ "$branch" != "main" ]; then
  echo "Not on main branch, exiting"
  exit 1
fi

git diff-index --quiet HEAD -- || (echo "There are uncommitted changes, exiting"; exit 1)

rm release/blender_zusi_studio_light.zip
mkdir blender_zusi_studio_light
cp -r README.md __init__.py zusi_lighting.py blender_zusi_studio_light
7z a -r -tzip release/blender_zusi_studio_light.zip blender_zusi_studio_light
rm -rf blender_zusi_studio_light

if [ "$1" != "upload" ]; then
  echo "Not uploading, call with 'upload' parameter to upload"
  exit 0
fi

if [ `git rev-parse main` != `git rev-parse origin/main` ]; then
  echo "Branch main is behind origin/main, please push first. Exiting"
  exit 1
fi

echo -n "Tag name (v140423): "
read tag_name

echo -n "Version name (Version 2014-04-23): "
read version_name

echo -n "Description (in German?): "
read descr

echo -n "GitHub personal access token: "
read token

curl -H "Authorization: token $token" https://api.github.com/repos/zusitools/blender_zusi_studio_light/releases -d "{\"target_commitish\":\"main\",\"tag_name\":\"$tag_name\",\"name\":\"$version_name\",\"body\":\"$descr\"}"

echo -n "Release ID: "
read release_id

curl -H "Content-Type:application/octet-stream" -H "Authorization: token $token" "https://uploads.github.com/repos/zusitools/blender_zusi_studio_light/releases/$release_id/assets?name=blender_zusi_studio_light.zip" --data-binary @release/blender_zusi_studio_light.zip
