package main

import (
	"archive/zip"
	"fmt"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"
)

func runTask(command, p string) {
	t := validate(p, command == "deploy")
	if command == "test" {
		return
	}
	if command == "build" {
		check(t.Attachment.Enabled, "配布物がありません")
		c := exec.Command("sh", "gen.sh")
		c.Dir = p
		c.Stdout = os.Stdout
		c.Stderr = os.Stderr
		must(c.Run())
		return
	}
	check(t.Status == "ready", "非公開登録には ready が必要です")
	url := strings.TrimRight(os.Getenv("CTFD_URL"), "/")
	token := os.Getenv("CTFD_TOKEN")
	check(strings.HasPrefix(url, "https://") && token != "", "CTFD_URL（HTTPS）と CTFD_TOKEN が必要です")
	f, e := os.CreateTemp("", "wolf-*.zip")
	must(e)
	defer os.Remove(f.Name())
	defer f.Close()
	z := zip.NewWriter(f)
	for _, name := range []string{"config.yml", p + "/task.yml"} {
		info, e := os.Lstat(name)
		must(e)
		check(info.Mode().IsRegular(), "通常ファイルのみ登録できます")
		w, e := z.Create(filepath.Base(name))
		must(e)
		_, e = w.Write(read(name))
		must(e)
	}
	if t.Attachment.Enabled && !t.Attachment.Dynamic {
		count := 0
		must(filepath.Walk(p+"/distfiles", func(path string, i os.FileInfo, e error) error {
			if e != nil {
				return e
			}
			if strings.HasPrefix(i.Name(), ".") {
				if i.IsDir() {
					return filepath.SkipDir
				}
				return nil
			}
			if i.IsDir() {
				return nil
			}
			check(i.Mode().IsRegular(), "通常ファイルのみ登録できます")
			w, e := z.Create(strings.TrimPrefix(path, p+"/"))
			must(e)
			_, e = w.Write(read(path))
			count++
			return e
		}))
		check(count > 0, "固定配布物が空です")
	}
	must(z.Close())
	_, e = f.Seek(0, 0)
	must(e)
	req, e := http.NewRequest("PUT", url+"/api/v1/wolf/drafts/"+p, f)
	must(e)
	req.Header.Set("Authorization", "Token "+token)
	req.Header.Set("Content-Type", "application/zip")
	client := http.Client{Timeout: 2 * time.Minute, CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse }}
	res, e := client.Do(req)
	must(e)
	defer res.Body.Close()
	check(res.StatusCode/100 == 2, "登録失敗 "+res.Status)
	fmt.Println("非公開登録しました", p)
}
