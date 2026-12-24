# 每日 08:00 Dashboard（不寄 Email）
1. 建立 GitHub repository，將 ZIP 解壓縮後的全部檔案（包含隱藏的 .github 目錄）上傳到根目錄。
2. Settings > Actions > General > Workflow permissions 設定 Read and write permissions。
3. Settings > Pages > Deploy from a branch，選 main / root，儲存。
4. Actions > Daily marketing dashboard > Run workflow 手動執行第一次。
5. 開啟 GitHub Pages 網址 https://帳號.github.io/儲存庫名稱/ 查看新聞。

排程為每天 00:00 UTC，即台灣 08:00；GitHub 排程可能延遲，無法保證準點。新聞來源為 Google 新聞 RSS，無法保證完整覆蓋指定媒體。若查詢失敗，保留已蒐集資料並記錄錯誤。不寄送 Email。GitHub Pages 一般為公開網站，請勿存放機密資訊。