package main

import (
	"fmt"
	"gopkg.in/yaml.v3"
	"os"
	"path/filepath"
	"regexp"
	"slices"
	"strconv"
	"strings"
)

type Score struct {
	Type                    string
	Initial, Minimum, Decay int
}
type Flag struct {
	Prefix, Type, Template, Value string
	Length                        int
}
type Config struct {
	Event                    map[string]string
	Categories, Difficulties []string
	Flag                     Flag
	Scoring                  Score
}
type Task struct {
	Name, Category, Difficulty, Status, Description string
	ID                                              string `yaml:"canonicalName"`
	Japanese                                        string `yaml:"descriptionJa"`
	Authors, Tags                                   []string
	Flag                                            Flag
	Scoring                                         Score
	Attachment                                      struct{ Enabled, Dynamic bool }
	Remote                                          struct{ Enabled bool }
}

var cfg Config
var slug = regexp.MustCompile("^[a-z0-9][a-z0-9_-]*$")

func check(ok bool, msg string) {
	if !ok {
		panic(msg)
	}
}
func must(e error) {
	if e != nil {
		panic(e)
	}
}
func read(p string) []byte { b, e := os.ReadFile(p); must(e); return b }
func pathOK(p string) bool {
	a, b, _ := strings.Cut(p, "/")
	return slug.MatchString(a) && slug.MatchString(b) && slices.Contains(cfg.Categories, a)
}
func write(p, s string, mode os.FileMode) {
	f, e := os.OpenFile(p, os.O_WRONLY|os.O_CREATE|os.O_EXCL, mode)
	must(e)
	_, e = f.WriteString(s)
	must(e)
	must(f.Close())
}
func create(p string, args []string) {
	check(pathOK(p), "ジャンルまたは問題名が不正です")
	for _, a := range args {
		check(slices.Contains([]string{"--attachment", "--remote", "--dynamic-attachment"}, a), "不明なオプション "+a)
	}
	dynamic := slices.Contains(args, "--dynamic-attachment")
	att := dynamic || slices.Contains(args, "--attachment")
	remote := slices.Contains(args, "--remote")
	cat, id, _ := strings.Cut(p, "/")
	must(os.MkdirAll(p, 0755))
	entries, e := os.ReadDir(p)
	must(e)
	check(len(entries) == 0, "空でないため作成を中止しました")
	r := strings.NewReplacer("__NAME__", id, "__CATEGORY__", cat, "__PREFIX__", cfg.Flag.Prefix, "__REMOTE__", strconv.FormatBool(remote), "__ATTACH__", strconv.FormatBool(att), "__DYNAMIC__", strconv.FormatBool(dynamic))
	for _, kind := range []string{"base", "remote", "attachment"} {
		if kind == "remote" && !remote || kind == "attachment" && !att {
			continue
		}
		root := "templates/" + kind
		must(filepath.Walk(root, func(src string, i os.FileInfo, e error) error {
			if e != nil {
				return e
			}
			rel, e := filepath.Rel(root, src)
			must(e)
			dst := filepath.Join(p, rel)
			if i.IsDir() {
				return os.MkdirAll(dst, 0755)
			}
			write(dst, r.Replace(string(read(src))), i.Mode().Perm())
			return nil
		}))
	}
	if att {
		must(os.Mkdir(p+"/distfiles", 0755))
		if dynamic {
			write(p+"/.gitignore", "/distfiles/\n", 0644)
		} else {
			write(p+"/distfiles/.gitkeep", "", 0644)
		}
	}
	fmt.Println("作成しました", p)
}
func validate(p string, release bool) Task {
	check(pathOK(p), "不正なパス "+p)
	t := Task{Scoring: cfg.Scoring, Flag: Flag{Length: cfg.Flag.Length}}
	must(decode(read(p+"/task.yml"), &t))
	check(t.Category+"/"+t.ID == p && t.Category == filepath.Dir(p) && t.Name != "", p+" 問題名またはカテゴリが不正です")
	check(slices.Contains(cfg.Difficulties, t.Difficulty), p+" 難易度が不正です")
	check(slices.Contains([]string{"draft", "testing", "ready", "published"}, t.Status), p+" 状態が不正です")
	if release || t.Status == "ready" || t.Status == "published" {
		check(strings.TrimSpace(t.Description) != "" && strings.TrimSpace(t.Japanese) != "" && len(t.Authors) > 0, p+" 日英の問題文と作問者が必要です")
	}
	f := t.Flag
	check(f.Type == "static" && f.Value != "" && f.Template == "" || f.Type == "dynamic" && strings.Count(f.Template, "{{dynamic}}") == 1 && f.Length > 0 && f.Value == "", p+" フラグ設定が不正です")
	s := t.Scoring
	check(s.Initial > 0 && (s.Type == "static" || s.Type == "dynamic" && s.Minimum >= 0 && s.Initial >= s.Minimum && s.Decay > 0), p+" 配点が不正です")
	read(p + "/solution/README.md")
	if t.Remote.Enabled {
		read(p + "/compose.yml")
	}
	if t.Attachment.Enabled {
		read(p + "/gen.sh")
	}
	if t.Attachment.Dynamic {
		check(t.Attachment.Enabled && f.Type == "dynamic" && strings.TrimSpace(string(read(p+"/.gitignore"))) == "/distfiles/", p+" 動的配布の設定を確認してください")
	}
	fmt.Println("検証成功", p)
	return t
}
func main() {
	defer func() {
		if e := recover(); e != nil {
			fmt.Fprintln(os.Stderr, "エラー", e)
			os.Exit(1)
		}
	}()
	a := os.Args[1:]
	if len(a) == 0 || a[0] == "--help" {
		fmt.Println("問題作成  wolf new <ジャンル> <問題名> [--remote] [--attachment | --dynamic-attachment]\n設定検証  wolf validate [ジャンル/問題名] [--release]\n生成・検証・非公開登録  wolf build|test|deploy <ジャンル/問題名>")
		return
	}
	must(decode(read("config.yml"), &cfg))
	switch a[0] {
	case "deploy", "build", "test":
		check(len(a) == 2, "問題のパスを指定してください")
		runTask(a[0], a[1])
	case "new":
		check(len(a) >= 3, "ジャンルと問題名が必要です")
		create(a[1]+"/"+a[2], a[3:])
	case "validate":
		release := a[len(a)-1] == "--release"
		if release {
			a = a[:len(a)-1]
		}
		check(len(a) <= 2, "引数が多すぎます")
		if len(a) == 2 {
			validate(a[1], release)
			return
		}
		paths, e := filepath.Glob("*/*/task.yml")
		must(e)
		for _, file := range paths {
			if file != "templates/base/task.yml" {
				validate(filepath.Dir(file), release)
			}
		}
	default:
		panic("不明なコマンドです。--help を参照してください")
	}
}

func decode(data []byte, v any) error {
	d := yaml.NewDecoder(strings.NewReader(string(data)))
	d.KnownFields(true)
	return d.Decode(v)
}
